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

t1, t2, t3, t4, t5 = st.tabs(["📊 Overview", "🌙 Night vs Day", "🧪 Experiment", "🔍 Drill down",
                             "💡 Solutions"])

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

# ---------- Tab 5: Solutions (compare two plans with today) ----------
with t5:
    st.subheader("Compare two plans with today")
    st.caption("Average night order, all cities, weeks 9 to 16. The filters on the left do not change this tab. "
               "These are estimates, not tested results. Refunds are not deducted.")

    base = df[(df.week_no >= 9) & (df.hour_band == NIGHT)]
    now = dict(gmv=base.gmv.mean(), discount=base.discount.mean(), fee=base.delivery_fee.mean(),
               rider=base.rider_cost.mean(), packaging=7.0,
               per_store=2300 / base.store_cost.mean())        # orders per store per night today
    orders_4w = len(base) / 2                                   # night orders in an average 4 weeks

    def work_out(stores, fee, discount, express, packed, kept, rider, now=now):
        """Margin per night order and 4-week total for one plan."""
        goods = 0.22 * (now["gmv"] - discount)
        express_income = 15 * express / 100
        packaging = now["packaging"] * (1 - packed / 100)
        per_store = now["per_store"] * (4 / stores) * (kept / 100)
        store = 2300 / per_store
        income = goods + fee + express_income
        margin = income - rider - packaging - store
        spare = income - rider - packaging                      # money left to pay for the store
        need = 100 * 2300 / (now["per_store"] * (4 / stores) * spare) if spare > 0 else None
        return {"Goods margin": goods, "Delivery fee": fee, "Express fee": express_income,
                "Rider": rider, "Packaging": packaging, "Night store": store,
                "Margin per order": margin, "4-week total": margin * orders_4w * kept / 100,
                "need": need}

    # ---------- Final plan ----------
    st.subheader("Final plan")
    FINAL = {"Bengaluru": (0, True), "Mumbai": (0, True),      # city: (delivery fee, keep discount)
             "Gurugram": (15, False), "Hyderabad": (15, False)}
    final_rows = []
    for city_name, g in base.groupby("city"):
        local = dict(gmv=g.gmv.mean(), discount=g.discount.mean(), fee=g.delivery_fee.mean(),
                     rider=g.rider_cost.mean(), packaging=7.0, per_store=2300 / g.store_cost.mean())
        fee, keep = FINAL[city_name]
        r = work_out(2, fee, local["discount"] if keep else 0.0, 10, 10, 100, local["rider"], now=local)
        final_rows.append({"City": city_name, "Delivery fee (Rs)": fee, "Discount": "Yes" if keep else "No",
                           "Margin per order today": round(g.margin.mean(), 2),
                           "Margin per order in plan": round(r["Margin per order"], 2),
                           "4-week total (Rs)": round(r["Margin per order"] * len(g) / 2)})
    final = pd.DataFrame(final_rows)
    k = st.columns(2)
    k[0].metric("Final plan: 4-week total", f"Rs {final['4-week total (Rs)'].sum():,.0f}", border=True)
    k[1].metric("Final plan: margin per order", f"Rs {final['4-week total (Rs)'].sum() / orders_4w:,.2f}", border=True)
    st.dataframe(final, hide_index=True, width="stretch")
    st.caption("2 night stores per city, 10% of customers pay Rs 15 express, 10% of orders need no packaging. "
               "Assumes order numbers stay the same. Not tested.")
    st.subheader("Try other plans")

    def choose(name, letter, fee_default):
        with st.container(border=True):
            st.markdown(f"### {name}")
            stores = st.radio("Night stores per city", [4, 2], index=1, horizontal=True, key=letter + "s")
            fee = st.radio("Delivery fee (Rs)", [0, 10, 15, 25], index=fee_default, horizontal=True, key=letter + "f")
            disc = st.toggle("Keep giving discount", value=True, key=letter + "d")
            express = st.slider("Customers paying Rs 15 for express (%)", 0, 50, 10, 5, key=letter + "e")
            packed = st.slider("Orders that need no extra packaging (%)", 0, 80, 10, 10, key=letter + "p")
            kept = st.slider("Orders we keep, compared with today (%)", 60, 120, 100, 5, key=letter + "k")
            rider = st.slider("Rider cost per order (Rs)", 40, 70, 58, 1, key=letter + "r")
        choice = dict(stores=stores, fee=fee, discount=now["discount"] if disc else 0.0,
                      express=express, packed=packed, kept=kept, rider=rider)
        return choice, work_out(**choice)

    a, b = st.columns(2)
    with a:
        ca, ra = choose("Plan A", "A", 0)
    with b:
        cb, rb = choose("Plan B", "B", 3)

    today = work_out(4, now["fee"], now["discount"], 0, 0, 100, now["rider"])
    plans = {"Today": today, "Plan A": ra, "Plan B": rb}

    k = st.columns(3)
    for col, (name, r) in zip(k, plans.items()):
        diff = r["Margin per order"] - today["Margin per order"]
        col.metric(f"{name}: margin per order", f"Rs {r['Margin per order']:,.2f}",
                   None if name == "Today" else f"{diff:,.2f} vs today", border=True)
        col.metric(f"{name}: 4-week total", f"Rs {r['4-week total']:,.0f}", border=True)

    with st.container(border=True):
        st.subheader("Margin per order")
        m = pd.DataFrame({"plan": list(plans), "rs": [r["Margin per order"] for r in plans.values()]})
        chart(px.bar(m, x="plan", y="rs", text_auto=".2f", color="plan",
                     color_discrete_sequence=["#94A3B8", "#4F46E5", "#0EA5E9"]), "Rs")

    rows = [k for k in today if k not in ("need", "4-week total")]
    st.dataframe(pd.DataFrame({n: {k: round(r[k], 2) for k in rows} for n, r in plans.items()}), width="stretch")

    st.subheader("Business impact: good and bad points")

    def points(c, r):
        good, bad = [], []
        if c["stores"] == 2:
            good.append("Half the store cost per order. This is the biggest saving.")
            bad.append("Stores are farther from customers: slower delivery and possibly more rider cost.")
        else:
            good.append("Delivery stays as fast as today.")
            bad.append("Store cost stays high.")
        if c["fee"] == 0:
            good.append("Free delivery is easy to trust and may bring more orders. In the test the extra orders faded to zero by week 16.")
            bad.append("No delivery income, so profit depends on order volume.")
        else:
            good.append(f"Rs {c['fee']} comes in on every order.")
            bad.append("Some customers may order less.")
        if c["discount"] == 0:
            good.append(f"Saves Rs {0.22 * now['discount']:,.2f} of margin per order.")
            bad.append("Customers who like offers may leave.")
        else:
            good.append("Offers keep customers interested.")
            bad.append("Discount lowers margin.")
        if c["express"]:
            good.append("Customers in a hurry can pay for speed. It is their choice.")
            bad.append("A late express order breaks trust. Extra rider cost is not included.")
        if c["packed"]:
            good.append("Less packaging: lower cost and less waste.")
            bad.append("Needs clear rules on what must still be packed (cold, leaking or fragile items).")
        return good, bad

    a, b = st.columns(2)
    for col, name, c, r in ((a, "Plan A", ca, ra), (b, "Plan B", cb, rb)):
        with col.container(border=True):
            st.markdown(f"### {name}")
            if r["need"] is None:
                st.error("Loses money at any number of orders.")
            elif r["Margin per order"] >= 0:
                st.success(f"Profitable. It stays so while we keep at least {r['need']:.0f}% of today's orders.")
            else:
                st.error(f"Loss. It needs at least {r['need']:.0f}% of today's orders to break even.")
            good, bad = points(c, r)
            st.markdown("**Good**\n" + "".join(f"\n- {x}" for x in good))
            st.markdown("**Bad**\n" + "".join(f"\n- {x}" for x in bad))

    st.subheader("Check each city: a plan can win overall and still lose in one city")
    rows = []
    for city_name, g in base.groupby("city"):
        local = dict(gmv=g.gmv.mean(), discount=g.discount.mean(), fee=g.delivery_fee.mean(),
                     rider=g.rider_cost.mean(), packaging=7.0, per_store=2300 / g.store_cost.mean())
        row = {"City": city_name}
        for name, c in (("Today", None), ("Plan A", ca), ("Plan B", cb)):
            if c is None:
                r = work_out(4, local["fee"], local["discount"], 0, 0, 100, local["rider"], now=local)
            else:
                r = work_out(**{**c, "discount": local["discount"] if c["discount"] else 0.0}, now=local)
            row[name] = round(r["Margin per order"], 2)
        rows.append(row)
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
