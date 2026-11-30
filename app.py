from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(
    page_title="Executive Retail BI Dashboard",
    page_icon="📊",
    layout="wide",
)


# Load dataset from relative path and cache it so filter changes stay fast
@st.cache_data
def load_data() -> pd.DataFrame:
    data_path = Path(__file__).parent / "data" / "SampleSuperstore.csv"
    df = pd.read_csv(data_path, encoding="latin1")

    for col in ["Sales", "Profit", "Discount", "Quantity"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Parse Order Date if available, otherwise map rows to a 12-month cycle for trend charts
    if "Order Date" in df.columns:
        df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
        df["YearMonth"] = df["Order Date"].dt.to_period("M").astype(str)
    else:
        months = pd.date_range("2025-07-01", periods=12, freq="MS").strftime("%Y-%m").tolist()
        df["YearMonth"] = [months[i % len(months)] for i in range(len(df))]

    df["Profit_Margin_Pct"] = np.where(df["Sales"] > 0, (df["Profit"] / df["Sales"]) * 100, 0.0)
    return df


df_raw = load_data()

# Sidebar OLAP filters
st.sidebar.header("🎛️ OLAP Slice & Dice Filters")

regions = sorted(df_raw["Region"].dropna().unique().tolist())
categories = sorted(df_raw["Category"].dropna().unique().tolist())
segments = sorted(df_raw["Segment"].dropna().unique().tolist())
ship_modes = sorted(df_raw["Ship Mode"].dropna().unique().tolist())

selected_regions = st.sidebar.multiselect("Region", options=regions, default=regions)
selected_categories = st.sidebar.multiselect("Category", options=categories, default=categories)
selected_segments = st.sidebar.multiselect("Customer Segment", options=segments, default=segments)
selected_ship_modes = st.sidebar.multiselect("Ship Mode", options=ship_modes, default=ship_modes)

# Apply selected filters to the dataframe
df = df_raw[
    (df_raw["Region"].isin(selected_regions))
    & (df_raw["Category"].isin(selected_categories))
    & (df_raw["Segment"].isin(selected_segments))
    & (df_raw["Ship Mode"].isin(selected_ship_modes))
].copy()

# Stop execution gracefully if the user clears all options in a filter
if df.empty:
    st.warning("⚠️ No records match your current filter selection. Select at least one option in each sidebar filter.")
    st.stop()

# Dashboard title and CSV export button
header_col, export_col = st.columns([4, 1])
with header_col:
    st.title("📊 Executive Retail BI & OLAP Dashboard")
    st.caption(f"Showing **{len(df):,}** of **{len(df_raw):,}** transactions across **{df['Region'].nunique()}** regions")

with export_col:
    st.write("")
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Export Filtered CSV",
        data=csv_bytes,
        file_name="filtered_superstore_olap.csv",
        mime="text/csv",
        use_container_width=True,
    )

# Calculate current KPI totals and compare against full dataset baseline
total_sales = df["Sales"].sum()
total_profit = df["Profit"].sum()
profit_margin = (total_profit / total_sales * 100) if total_sales > 0 else 0.0
avg_discount = df["Discount"].mean() * 100

base_sales = df_raw["Sales"].sum()
base_margin = (df_raw["Profit"].sum() / base_sales * 100) if base_sales > 0 else 0.0
base_discount = df_raw["Discount"].mean() * 100

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Revenue", f"${total_sales:,.0f}", f"{(total_sales / base_sales * 100):.1f}% of Total")
k2.metric("Net Profit", f"${total_profit:,.0f}", f"{profit_margin - base_margin:+.1f} pts vs baseline")
k3.metric("Profit Margin", f"{profit_margin:.1f}%", f"Target: 15.0% ({profit_margin - 15.0:+.1f} pts)")
k4.metric("Avg Discount Rate", f"{avg_discount:.1f}%", f"{avg_discount - base_discount:+.1f} pts vs avg", delta_color="inverse")

# Group by category to flag low-margin categories automatically
cat_perf = (
    df.groupby("Category", as_index=False)
    .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
)
cat_perf["Margin"] = np.where(cat_perf["Sales"] > 0, cat_perf["Profit"] / cat_perf["Sales"] * 100, 0)
top_cat = cat_perf.sort_values("Profit", ascending=False).iloc[0]
low_cat = cat_perf.sort_values("Margin", ascending=True).iloc[0]

if low_cat["Margin"] < 10.0:
    st.warning(
        f"⚠️ **Action Needed:** **{low_cat['Category']}** margin is at **{low_cat['Margin']:.1f}%** "
        f"(${low_cat['Profit']:,.0f} profit on ${low_cat['Sales']:,.0f} sales). "
        f"Review discounting levels in this category."
    )
else:
    st.success(
        f"✅ **Healthy Margins:** All selected categories exceed the 10% margin threshold. "
        f"**{top_cat['Category']}** leads profit at **${top_cat['Profit']:,.0f}** ({top_cat['Margin']:.1f}% margin)."
    )