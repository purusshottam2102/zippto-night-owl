import pandas as pd
import plotly.express as px
import streamlit as st

# ---------- Page setup ----------
st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")

# Small style changes: less empty space at the top, neater tabs
st.markdown("""<style>
.block-container {padding-top: 2.5rem; max-width: 1300px;}
[data-testid="stMetricValue"] {font-size: 1.6rem;}
.stTabs [data-baseweb="tab"] {font-size: 1rem; padding: 0 1rem;}
</style>""", unsafe_allow_html=True)

COLORS = ["#4F46E5", "#0EA5E9", "#F59E0B", "#10B981", "#EF4444"]
USERS = {"free_delivery": 21098, "control": 20902}   # users assigned to each group
NIGHT = "1. Night 00-04"


@st.cache_data
def load():
    return pd.read_parquet("data/app_orders.parquet")


df = load()


def chart(fig, ytitle=""):
    """Give every chart the same clean look."""
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=400,
                      legend=dict(orientation="h", yanchor="top", y=-0.28, x=0, title_text=""),
                      yaxis_title=ytitle, xaxis_title="")
    st.plotly_chart(fig, width="stretch")


def repeat_rate(x):
    c = x.customer_id.value_counts()
    return 100 * (c >= 2).mean() if len(c) else 0


def summary(data, by):
    g = data.groupby(by)
    return pd.DataFrame({"orders": g.size(), "gmv": g.gmv.sum(), "aov": g.gmv.mean(),
                         "margin_per_order": g.margin.mean(), "total_margin": g.margin.sum(),
                         "on_time_pct": 100 * g.on_time.mean()}).reset_index().round(2)


TABLE = {
    "city": "City", "store_id": "Store", "orders": st.column_config.NumberColumn("Orders", format="%d"),
    "gmv": st.column_config.NumberColumn("GMV (Rs)", format="%.0f"),
    "aov": st.column_config.NumberColumn("AOV (Rs)", format="%.2f"),
    "margin_per_order": st.column_config.NumberColumn("Margin / order (Rs)", format="%.2f"),
    "total_margin": st.column_config.NumberColumn("Total margin (Rs)", format="%.0f"),
    "on_time_pct": st.column_config.NumberColumn("On-time %", format="%.2f"),
}

# ---------- Filters ----------
sb = st.sidebar
sb.title("🌙 Zippto")
sb.caption("Choose what to look at")


def pick(label, col):
    opts = sorted(df[col].dropna().unique())
    return sb.multiselect(label, opts, default=opts)


cities = pick("City", "city")
bands = pick("Hour band", "hour_band")
groups = pick("Experiment group", "experiment_group")
weeks = sb.slider("Week (9 to 16 = since launch)", 1, 16, (9, 16))

f = df[df.city.isin(cities) & df.hour_band.isin(bands)
       & df.experiment_group.isin(groups) & df.week_no.between(*weeks)]

# ---------- Header ----------
st.title("Night Owl: are late-night orders making money?")
st.caption("Cleaned, delivered orders · Night = 00:00 to 04:00 IST · Night delivery launched in week 9 (28 Sep 2026)")

if f.empty:
    st.warning("No orders for these filters. Choose more options on the left.")
    st.stop()

night, day = f[f.hour_band == NIGHT], f[f.hour_band != NIGHT]

# One-line answer that changes with the filters
if len(night):
    m = night.margin.mean()
    total = night.margin.sum()
    if m < 0:
        st.error(f"**Night orders are losing money:** Rs {abs(m):,.2f} per order, "
                 f"Rs {abs(total):,.0f} in total for this selection.")
    else:
        st.success(f"**Night orders are making money:** Rs {m:,.2f} per order in this selection.")

# ---------- Headline numbers ----------
k = st.columns(3)
k[0].metric("Orders", f"{len(f):,}", border=True)
k[1].metric("GMV", f"Rs {f.gmv.sum() / 1e7:,.2f} Cr", border=True, help=f"Rs {f.gmv.sum():,.0f}")
k[2].metric("Average order value", f"Rs {f.gmv.mean():,.2f}", border=True)
k = st.columns(3)
k[0].metric("Margin per order", f"Rs {f.margin.mean():,.2f}", border=True)
k[1].metric("Repeat rate", f"{repeat_rate(f):.2f}%", border=True,
            help="Customers with 2 or more orders within the current filters")
k[2].metric("On-time delivery", f"{100 * f.on_time.mean():.2f}%", border=True)

t1, t2, t3, t4 = st.tabs(["📊 Overview", "🌙 Night vs Day", "🧪 Experiment", "🔍 Drill down"])

# ---------- Tab 1: Overview ----------
with t1:
    a, b = st.columns(2)
    with a.container(border=True):
        st.subheader("Margin per order by hour band")
        chart(px.bar(summary(f, ["hour_band", "city"]), x="hour_band", y="margin_per_order",
                     color="city", barmode="group", color_discrete_sequence=COLORS), "Rs")
    with b.container(border=True):
        st.subheader("Margin per order by week")
        chart(px.line(summary(f, ["week_no", "hour_band"]), x="week_no", y="margin_per_order",
                      color="hour_band", markers=True, color_discrete_sequence=COLORS), "Rs")
    with st.container(border=True):
        st.subheader("Orders by week")
        chart(px.bar(summary(f, ["week_no", "city"]), x="week_no", y="orders",
                     color="city", color_discrete_sequence=COLORS), "Orders")

# ---------- Tab 2: Night vs Day ----------
with t2:
    if not len(night) or not len(day):
        st.info("Select the night band and at least one day band to compare them.")
    else:
        k = st.columns(3)
        k[0].metric("Night margin per order", f"Rs {night.margin.mean():,.2f}",
                    f"{night.margin.mean() - day.margin.mean():,.2f} vs day", border=True)
        k[1].metric("Night order value", f"Rs {night.gmv.mean():,.2f}",
                    f"{night.gmv.mean() - day.gmv.mean():,.2f} vs day", border=True)
        k[2].metric("Night on-time", f"{100 * night.on_time.mean():.2f}%",
                    f"{100 * (night.on_time.mean() - day.on_time.mean()):.2f} points vs day", border=True)

        with st.container(border=True):
            st.subheader("Where the money goes (average per order)")
            names = {"net_revenue": "Net revenue", "rider_cost": "Rider cost",
                     "packaging_cost": "Packaging", "store_cost": "Night store cost", "margin": "Margin"}
            rows = [{"item": label, "when": when, "rs": pd.to_numeric(d[col]).mean()}
                    for col, label in names.items() for when, d in (("Day", day), ("Night", night))]
            chart(px.bar(pd.DataFrame(rows), x="item", y="rs", color="when", barmode="group",
                         text_auto=".1f", color_discrete_sequence=["#F59E0B", "#4F46E5"]), "Rs")

        with st.container(border=True):
            st.subheader("Night margin per order by city")
            c = summary(night, "city").sort_values("margin_per_order")
            c["result"] = c.margin_per_order.apply(lambda v: "Profit" if v >= 0 else "Loss")
            chart(px.bar(c, x="margin_per_order", y="city", orientation="h", color="result",
                         text_auto=".2f", color_discrete_map={"Profit": "#10B981", "Loss": "#EF4444"}))

# ---------- Tab 3: Experiment ----------
with t3:
    st.subheader("Free night delivery vs control")
    st.caption("This tab always uses all cities and weeks 9 to 16, so the filters on the left do not change it.")
    exp = df[(df.week_no >= 9) & (df.hour_band == NIGHT)]
    n = exp.experiment_group.value_counts()
    per_user = {g: n[g] / USERS[g] for g in USERS}
    lift = 100 * (per_user["free_delivery"] / per_user["control"] - 1)
    k = st.columns(3)
    k[0].metric("Night orders per user: free", f"{per_user['free_delivery']:.4f}", border=True)
    k[1].metric("Night orders per user: control", f"{per_user['control']:.4f}", border=True)
    k[2].metric("Lift from free delivery", f"{lift:.2f}%", border=True)

    w = exp.groupby(["week_no", "experiment_group"]).size().unstack()
    w = 100 * ((w.free_delivery / USERS["free_delivery"]) / (w.control / USERS["control"]) - 1)
    with st.container(border=True):
        st.subheader("The lift faded week by week")
        chart(px.line(w.reset_index(name="lift"), x="week_no", y="lift", markers=True,
                      color_discrete_sequence=COLORS), "Lift in night orders (%)")

    st.subheader("Night orders by group")
    st.dataframe(summary(exp, "experiment_group"), hide_index=True, width="stretch",
                 column_config={**TABLE, "experiment_group": "Group"})

# ---------- Tab 4: Drill down ----------
with t4:
    st.subheader("1. Cities")
    st.dataframe(summary(f, "city"), hide_index=True, width="stretch", column_config=TABLE)

    city = st.selectbox("Choose a city", sorted(f.city.unique()))
    in_city = f[f.city == city]
    st.subheader(f"2. Stores in {city}")
    st.dataframe(summary(in_city, "store_id"), hide_index=True, width="stretch", column_config=TABLE)

    store = st.selectbox("Choose a store", sorted(in_city.store_id.unique()))
    st.subheader(f"3. Latest 500 orders of {store}")
    orders = in_city[in_city.store_id == store].sort_values(["order_date", "hour"], ascending=False).head(500)
    st.dataframe(orders, hide_index=True, width="stretch")
    st.download_button("⬇️ Download these orders (CSV)", orders.to_csv(index=False), f"{store}_orders.csv")
