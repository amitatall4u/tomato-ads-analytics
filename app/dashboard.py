from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Tomato Ads Analytics",
    page_icon="🍅",
    layout="wide",
)

ROOT = Path(__file__).resolve().parent.parent
PANEL_PATH = ROOT / "data" / "city_week_panel.csv"
PARALLEL_TRENDS_IMG = ROOT / "docs" / "parallel_trends.png"
WEEK21_BRIDGE_IMG = ROOT / "docs" / "week21_bridge.png"

st.title("Tomato Ads Analytics Dashboard")
st.caption("Incrementality (M3 DiD) & Week-21 GMV Dip (M4) across 9 cities")

@st.cache_data
def load_panel(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "city" in df.columns:
        df["city"] = df["city"].astype(str)
    if "week" in df.columns:
        df["week"] = df["week"].astype(str)
    return df

if not PANEL_PATH.exists():
    st.error(f"Missing data file: `{PANEL_PATH}`. Make sure `data/city_week_panel.csv` is committed.")
    st.stop()

df = load_panel(PANEL_PATH)

# Sidebar filters
st.sidebar.header("Filters")
cities = sorted(df["city"].dropna().unique()) if "city" in df.columns else []
selected_cities = st.sidebar.multiselect("Cities", cities, default=cities)

filtered = df[df["city"].isin(selected_cities)] if (cities and selected_cities) else df.copy()

tab_ads, tab_rest = st.tabs(["Ads Team View", "Restaurant View"])

with tab_ads:
    st.subheader("Ads Team — Incrementality & Campaign Impact")
    c1, c2, c3, c4 = st.columns(4)

    total_gmv = filtered["delivered_gmv"].sum() if "delivered_gmv" in filtered.columns else 0
    total_orders = filtered["delivered_orders"].sum() if "delivered_orders" in filtered.columns else 0
    total_spend = filtered["ad_spend"].sum() if "ad_spend" in filtered.columns else 0
    avg_rain = filtered["rain_mm"].mean() if "rain_mm" in filtered.columns else 0

    c1.metric("Delivered GMV", f"₹{total_gmv:,.0f}")
    c2.metric("Delivered Orders", f"{total_orders:,.0f}")
    c3.metric("Ad Spend", f"₹{total_spend:,.0f}")
    c4.metric("iROAS (M3 DiD)", "1.17x")

    col_l, col_r = st.columns(2)
    with col_l:
        if {"week", "delivered_gmv", "city"}.issubset(filtered.columns):
            fig_gmv = px.line(
                filtered,
                x="week",
                y="delivered_gmv",
                color="city",
                title="Weekly Delivered GMV by City",
                markers=True,
            )
            st.plotly_chart(fig_gmv, use_container_width=True)
    with col_r:
        if {"week", "ad_spend", "city"}.issubset(filtered.columns):
            fig_spend = px.bar(
                filtered,
                x="week",
                y="ad_spend",
                color="city",
                title="Weekly Ad Spend by City",
            )
            st.plotly_chart(fig_spend, use_container_width=True)

    st.markdown("### Saved Diagnostic Charts")
    img_col1, img_col2 = st.columns(2)
    with img_col1:
        if PARALLEL_TRENDS_IMG.exists():
            st.image(str(PARALLEL_TRENDS_IMG), caption="M3 Parallel Trends (DiD)", use_container_width=True)
        else:
            st.info("`docs/parallel_trends.png` not found in repo.")
    with img_col2:
        if WEEK21_BRIDGE_IMG.exists():
            st.image(str(WEEK21_BRIDGE_IMG), caption="M4 Week-21 GMV Dip Bridge (Chennai -2.34%)", use_container_width=True)
        else:
            st.info("`docs/week21_bridge.png` not found in repo.")

with tab_rest:
    st.subheader("Restaurant View — City-Level Performance")
    if "city" in filtered.columns:
        agg_cols = {c: "sum" for c in ["delivered_gmv", "delivered_orders", "ad_spend"] if c in filtered.columns}
        if "rain_mm" in filtered.columns:
            agg_cols["rain_mm"] = "mean"
        summary = filtered.groupby("city", as_index=False).agg(agg_cols)
        if {"delivered_gmv", "delivered_orders"}.issubset(summary.columns):
            summary["aov_inr"] = summary["delivered_gmv"] / summary["delivered_orders"].replace(0, pd.NA)
        st.dataframe(summary, use_container_width=True)

        if "delivered_gmv" in summary.columns:
            fig_city = px.bar(
                summary.sort_values("delivered_gmv", ascending=False),
                x="city",
                y="delivered_gmv",
                title="Total Delivered GMV by City",
                text_auto=".2s",
            )
            st.plotly_chart(fig_city, use_container_width=True)
    else:
        st.dataframe(filtered, use_container_width=True)