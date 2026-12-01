# 📊 Executive Retail BI & OLAP Dashboard

| Student Name | Seat Number | Institution |
| :--- | :--- | :--- |
| Mohamed Ahmed Almaz | 57879 | Faculty of Business, Alexandria University |

An interactive Business Intelligence and OLAP analytics dashboard built with **Streamlit**, **Plotly**, and **Pandas** on the **Sample Superstore** retail dataset.

## 🚀 Live Deployment
- **Live App URL:**: https://olap-sales-dashboard-kswdon9eayv7hbd2gbhoxv.streamlit.app/

## 📸 Dashboard Preview
![Executive KPIs, Category Margin, and Monthly Revenue Trends](dashboard-kpis-and-trends.png)
![Sub-Category OLS Scatter Plot and Regional Executive Scorecard](subcategory-scatter-and-scorecard.png)

## ✨ Features
- **OLAP Slice & Dice Filtering:** Multi-select sidebar filters for `Region`, `Category`, `Customer Segment`, and `Ship Mode` with empty-state protection.
- **Executive KPI Scorecards:** Real-time metrics for Total Revenue, Net Profit, Profit Margin (vs. 15% target), and Average Discount Rate.
- **Automated Insight Engine:** Dynamic rule-based business alerts highlighting margin risks and top-performing categories.
- **Interactive Plotly Visuals:**
  1. Ranked Horizontal Bar Chart (Revenue color-encoded by Profit Margin %).
  2. Dual-Axis Monthly Trend (Revenue bars + Margin % line).
  3. 4D Sub-Category Bubble Scatter with OLS Regression Trendline.
  4. Regional Scorecard with inline progress bars and 6-period sparklines.
- **One-Click Data Export:** Download any filtered OLAP slice directly as CSV.

## 🛠️ Local Setup
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py