import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    return pd.read_parquet("data/orders_clean.parquet"), pd.read_parquet("data/store_nights.parquet")
o, sn = load()

st.title("Zippto Night Owl: do late nights pay?")
f = st.sidebar
period = f.radio("Period", ["Since launch (28 Sep)", "All 16 weeks"])
if period.startswith("Since"):
    o = o[o.since_launch]
city = f.multiselect("City", sorted(o.city.unique()))
band = f.multiselect("Hour band", ["00-04", "04-06", "06-22", "22-24"])
week = f.multiselect("Week (Monday)", sorted(o.week.astype(str).str[:10].unique()))
grp = f.multiselect("Experiment group", ["control", "free_delivery"])
wk = o.week.astype(str).str[:10]
mask = pd.Series(True, index=o.index)
if city: mask &= o.city.isin(city)
if band: mask &= o.band.isin(band)
if week: mask &= wk.isin(week)
if grp: mask &= o.grp.isin(grp)
d = o[mask].assign(week=wk[mask], on_time=lambda x: x.mins <= x.promised)
if d.empty:
    st.warning("No orders match these filters."); st.stop()

night = d[d.night & d.since_launch].groupby("customer_id").size()
k = st.columns(6)
k[0].metric("Delivered orders", f"{len(d):,}")
k[1].metric("GMV", f"₹{d.gmv.sum()/1e7:.2f} Cr")
k[2].metric("AOV", f"₹{d.gmv.mean():.0f}")
k[3].metric("Margin / order", f"₹{d.cm.mean():.2f}")
k[4].metric("Night repeat rate", f"{(night >= 2).mean()*100:.1f}%" if len(night) else "n/a")
k[5].metric("On-time", f"{d.on_time.mean()*100:.1f}%")
st.caption("Margin = 22% of (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost "
           "(₹2,300 per store-night, shared across that night's orders). Refunds are not deducted. "
           "Repeat rate counts night orders since launch.")

def summary(by):
    return d.groupby(by).agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                             margin_per_order=("cm", "mean"), margin=("cm", "sum"),
                             on_time=("on_time", "mean")).reset_index()

a, b = st.columns(2)
a.plotly_chart(px.bar(summary("band"), x="band", y="margin_per_order", title="Margin per order by hour band"), width="stretch")
b.plotly_chart(px.bar(summary("city"), x="city", y="margin_per_order", title="Margin per order by city"), width="stretch")
w = summary(["week", "band"])
a.plotly_chart(px.line(w, x="week", y="orders", color="band", title="Weekly orders", log_y=True), width="stretch")
b.plotly_chart(px.line(w, x="week", y="margin_per_order", color="band", title="Weekly margin per order"), width="stretch")

st.subheader("Drill down: city → store → hour")
c = st.selectbox("City to drill into", sorted(d.city.unique()))
st.dataframe(summary("city").round(2), hide_index=True)
dc = d[d.city == c]
s = st.selectbox("Store", ["All stores"] + sorted(dc.store_id.unique()))
full = d
d = dc
st.dataframe(summary("store_id").round(2), hide_index=True)
if s != "All stores":
    d = dc[dc.store_id == s]
st.dataframe(summary("hr").round(2), hide_index=True)
d = full

st.subheader("Experiment: free night delivery vs control (all users, unfiltered)")
r = pd.read_csv("data/experiment_results.csv")
x = pd.read_csv("data/experiment_weekly.csv")
fig = px.line(x, x="week", y="lift", markers=True, title="Lift in night orders per assigned user, % (95% CI)")
fig.update_traces(error_y=dict(type="data", symmetric=False, array=x.hi - x.lift, arrayminus=x.lift - x.lo))
fig.add_hline(y=0, line_dash="dash")
st.plotly_chart(fig, width="stretch")
st.dataframe(r.round(4), hide_index=True)

st.subheader("Bonus: 4-week night demand forecast")
st.plotly_chart(px.line(pd.read_csv("data/forecast.csv"), x="date", y="night_orders"), width="stretch")
st.caption("Recent 2-week level × day-of-week pattern. 14-day backtest error (MAPE) about 3.3%.")
