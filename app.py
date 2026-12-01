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

    st.divider()

# Top row charts: Category Bar Chart & Monthly Dual-Axis Trend
col_left, col_right = st.columns(2)

# Horizontal bar chart ranking categories by revenue and coloring by profit margin
with col_left:
    st.subheader("1. Category Revenue & Profit Margin %")
    cat_sorted = cat_perf.sort_values("Sales", ascending=True)
    fig_bar = px.bar(
        cat_sorted,
        x="Sales",
        y="Category",
        orientation="h",
        color="Margin",
        color_continuous_scale="Tealgrn",
        text_auto=".3s",
        template="plotly_dark",
        labels={"Sales": "Revenue ($)", "Margin": "Margin %"},
    )
    fig_bar.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_bar, use_container_width=True)

# Dual-axis chart combining monthly revenue bars with a profit margin % line
with col_right:
    st.subheader("2. Monthly Revenue vs. Profit Margin %")
    monthly = (
        df.groupby("YearMonth", as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
        .sort_values("YearMonth")
    )
    monthly["Margin_Pct"] = np.where(monthly["Sales"] > 0, monthly["Profit"] / monthly["Sales"] * 100, 0)

    fig_dual = make_subplots(specs=[[{"secondary_y": True}]])
    fig_dual.add_trace(
        go.Bar(
            x=monthly["YearMonth"],
            y=monthly["Sales"],
            name="Revenue ($)",
            marker_color="#3B82F6",
        ),
        secondary_y=False,
    )
    fig_dual.add_trace(
        go.Scatter(
            x=monthly["YearMonth"],
            y=monthly["Margin_Pct"],
            name="Margin %",
            mode="lines+markers",
            line=dict(color="#10B981", width=3),
        ),
        secondary_y=True,
    )
    fig_dual.update_layout(
        hovermode="x unified",
        template="plotly_dark",
        height=380,
        margin=dict(l=10, r=10, t=20, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig_dual.update_yaxes(title_text="Revenue ($)", secondary_y=False)
    fig_dual.update_yaxes(title_text="Margin %", secondary_y=True)
    st.plotly_chart(fig_dual, use_container_width=True)

# Bubble scatter comparing sub-category sales, profit, and units sold with an OLS trendline
st.subheader("3. Sub-Category Sales vs. Profit & Discount Impact (OLS Trendline)")
subcat = (
    df.groupby(["Category", "Sub-Category"], as_index=False)
    .agg(
        Sales=("Sales", "sum"),
        Profit=("Profit", "sum"),
        Quantity=("Quantity", "sum"),
        Avg_Discount=("Discount", "mean"),
    )
)
subcat["Avg_Discount_Pct"] = subcat["Avg_Discount"] * 100

fig_scatter = px.scatter(
    subcat,
    x="Sales",
    y="Profit",
    size="Quantity",
    color="Category",
    hover_name="Sub-Category",
    hover_data={"Avg_Discount_Pct": ":.1f", "Sales": ":$,.0f", "Profit": ":$,.0f"},
    trendline="ols",
    template="plotly_dark",
    labels={"Sales": "Total Sales ($)", "Profit": "Total Profit ($)", "Quantity": "Units Sold"},
)
fig_scatter.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
st.plotly_chart(fig_scatter, use_container_width=True)

# Regional summary table with progress bars and 6-period sales sparklines
st.subheader("4. Regional Executive Scorecard")
reg_summary = (
    df.groupby("Region", as_index=False)
    .agg(
        Revenue=("Sales", "sum"),
        Profit=("Profit", "sum"),
        Avg_Discount=("Discount", "mean"),
    )
)
reg_summary["Margin_Pct"] = np.where(reg_summary["Revenue"] > 0, reg_summary["Profit"] / reg_summary["Revenue"] * 100, 0)
reg_summary["Avg_Discount"] = reg_summary["Avg_Discount"] * 100

# Build the last 6 periods of sales per region for the inline sparkline column
recent_months = sorted(df["YearMonth"].unique())[-6:]
sparkline_map = {}
for reg in reg_summary["Region"]:
    reg_m = (
        df[(df["Region"] == reg) & (df["YearMonth"].isin(recent_months))]
        .groupby("YearMonth")["Sales"]
        .sum()
        .reindex(recent_months, fill_value=0)
        .tolist()
    )
    sparkline_map[reg] = reg_m

reg_summary["Trend"] = reg_summary["Region"].map(sparkline_map)
max_rev = float(reg_summary["Revenue"].max()) if not reg_summary.empty else 1.0

st.dataframe(
    reg_summary[["Region", "Revenue", "Margin_Pct", "Avg_Discount", "Trend"]],
    use_container_width=True,
    hide_index=True,
    column_config={
        "Revenue": st.column_config.ProgressColumn(
            "Revenue ($)",
            format="$%,.0f",
            min_value=0,
            max_value=max_rev,
        ),
        "Margin_Pct": st.column_config.NumberColumn(
            "Profit Margin",
            format="%.1f%%",
        ),
        "Avg_Discount": st.column_config.NumberColumn(
            "Avg Discount",
            format="%.1f%%",
        ),
        "Trend": st.column_config.LineChartColumn(
            "6-Period Sales Trend",
        ),
    },
)