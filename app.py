# app.py: Zippto Night Owl dashboard
import pandas as pd, plotly.express as px, streamlit as st

# page ka naam aur chaudai
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

# data ek baar padho aur yaad rakho
@st.cache_data
def load():
    return pd.read_parquet("data/app_orders.parquet")
df = load()

st.title("Zippto Night Owl: are late-night orders making money?")
st.caption("Cleaned, delivered orders. Night = 00:00-04:00 IST. Night launched in week 9 (28 Sep 2026). "
           "Night store cost is spread over the orders of each store-night.")

# left side ke filters
sb = st.sidebar
sb.header("Filters")
def pick(label, col):
    opts = sorted(df[col].dropna().unique())
    return sb.multiselect(label, opts, default=opts)
cities = pick("City", "city")
bands = pick("Hour band", "hour_band")
groups = pick("Experiment group", "experiment_group")
weeks = sb.slider("Week (9 to 16 = since launch)", 1, 16, (9, 16))
f = df[df.city.isin(cities) & df.hour_band.isin(bands) & df.experiment_group.isin(groups) & df.week_no.between(*weeks)]
if f.empty:
    st.warning("No orders for these filters."); st.stop()

def repeat_rate(x):
    c = x.customer_id.value_counts()
    return 100 * (c >= 2).mean()

# upar ke 6 bade number
k = st.columns(6)
k[0].metric("Orders", f"{len(f):,}")
k[1].metric("GMV (Rs)", f"{f.gmv.sum():,.0f}")
k[2].metric("AOV (Rs)", f"{f.gmv.mean():,.2f}")
k[3].metric("Margin / order (Rs)", f"{f.margin.mean():,.2f}")
k[4].metric("Repeat rate", f"{repeat_rate(f):.2f}%", help="Customers with 2+ orders within the current filters")
k[5].metric("On-time", f"{100 * f.on_time.mean():.2f}%")

# kisi bhi column ke hisaab se summary table
def summary(by):
    g = f.groupby(by)
    return pd.DataFrame({"orders": g.size(), "gmv": g.gmv.sum(), "aov": g.gmv.mean(),
                         "margin_per_order": g.margin.mean(), "total_margin": g.margin.sum(),
                         "on_time_pct": 100 * g.on_time.mean()}).reset_index().round(2)

# charts
a, b = st.columns(2)
a.subheader("Margin per order by hour band")
a.plotly_chart(px.bar(summary(["hour_band", "city"]), x="hour_band", y="margin_per_order", color="city", barmode="group"), width="stretch")
b.subheader("Margin per order by week")
w = summary(["week_no", "hour_band"])
b.plotly_chart(px.line(w, x="week_no", y="margin_per_order", color="hour_band", markers=True), width="stretch")
a, b = st.columns(2)
a.subheader("Orders by week")
a.plotly_chart(px.bar(summary(["week_no", "city"]), x="week_no", y="orders", color="city"), width="stretch")
b.subheader("Experiment groups")
b.dataframe(summary("experiment_group"), hide_index=True, width="stretch")

# drill-down: city, store, orders
st.header("Drill down: city, then store, then orders")
st.subheader("1. Cities")
st.dataframe(summary("city"), hide_index=True, width="stretch")
city = st.selectbox("Choose a city", sorted(f.city.unique()))
st.subheader(f"2. Stores in {city}")
st.dataframe(summary("store_id")[lambda t: t.store_id.isin(f[f.city == city].store_id.unique())], hide_index=True, width="stretch")
store = st.selectbox("Choose a store", sorted(f[f.city == city].store_id.unique()))
st.subheader(f"3. Latest 500 orders of {store}")
st.dataframe(f[f.store_id == store].sort_values(["order_date", "hour"], ascending=False).head(500), hide_index=True, width="stretch")
