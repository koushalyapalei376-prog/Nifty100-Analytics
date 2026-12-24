
import streamlit as st
import pandas as pd

from src.dashboard.utils.db import get_companies, get_ratios

st.set_page_config(page_title="Stock Screener", layout="wide")

st.title("🔎 Nifty 100 Stock Screener")
st.caption("Filter and discover companies using financial indicators")

companies = get_companies()

if companies.empty:
    st.warning("Company data is unavailable.")
    st.stop()

# Load the latest financial ratios for each company
frames = []

for ticker in companies["company_id"].dropna().unique():
    data = get_ratios(ticker)

    if not data.empty:
        data = data.sort_values("year")
        frames.append(data.iloc[-1])

if frames:
    financials = pd.DataFrame(frames)
    financials = financials.drop_duplicates(subset=["company_id"])
    df = companies.merge(financials, on="company_id", how="left")
else:
    df = companies.copy()

# Preset strategies
st.subheader("Strategy Presets")

presets = {
    "All Companies": {},
    "Quality": {"roe": 15},
    "Value": {"pe": 25},
    "Growth": {"sales": 10},
    "Dividend": {"dividend": 1},
    "Debt-Free": {"debt": 0.5},
    "Turnaround": {"profit": 0},
}

selected_preset = st.selectbox(
    "Choose a screening strategy",
    list(presets.keys())
)

st.divider()

st.subheader("Financial Filters")

c1, c2 = st.columns(2)

with c1:
    min_roe = st.slider("Minimum ROE (%)", 0.0, 100.0, 0.0)
    max_de = st.slider("Maximum Debt to Equity", 0.0, 10.0, 10.0)
    min_sales_growth = st.slider("Minimum Sales Growth (%)", -50.0, 100.0, -50.0)
    min_opm = st.slider("Minimum Operating Profit Margin (%)", -50.0, 100.0, -50.0)
    min_dividend = st.slider("Minimum Dividend Yield (%)", 0.0, 20.0, 0.0)

with c2:
    max_pe = st.slider("Maximum P/E Ratio", 0.0, 200.0, 200.0)
    min_coverage = st.slider("Minimum Interest Coverage", 0.0, 100.0, 0.0)
    min_fcf = st.slider("Minimum Free Cash Flow (Cr)", -10000.0, 10000.0, -10000.0)
    min_eps = st.slider("Minimum EPS", -500.0, 1000.0, -500.0)
    min_asset_turnover = st.slider("Minimum Asset Turnover", 0.0, 20.0, 0.0)

# Apply preset values
preset = presets[selected_preset]

if preset:
    if "roe" in preset:
        min_roe = preset["roe"]
    if "pe" in preset:
        max_pe = preset["pe"]
    if "sales" in preset:
        min_sales_growth = preset["sales"]
    if "dividend" in preset:
        min_dividend = preset["dividend"]
    if "debt" in preset:
        max_de = preset["debt"]

# Filter data
result = df.copy()

filters = [
    ("roe_percentage", min_roe, "min"),
    ("debt_to_equity", max_de, "max"),
    ("compounded_sales_growth", min_sales_growth, "min"),
    ("operating_profit_margin_pct", min_opm, "min"),
    ("dividend_yield_pct", min_dividend, "min"),
    ("pe_ratio", max_pe, "max"),
    ("interest_coverage", min_coverage, "min"),
    ("free_cash_flow_cr", min_fcf, "min"),
    ("earnings_per_share", min_eps, "min"),
    ("asset_turnover", min_asset_turnover, "min"),
]

for column, value, condition in filters:
    if column in result.columns:
        numeric = pd.to_numeric(result[column], errors="coerce")
        if condition == "min":
            result = result[numeric >= value]
        else:
            result = result[numeric <= value]

st.divider()

st.subheader("Screening Results")

st.metric("Matching Companies", len(result))

display_columns = [
    column for column in [
        "company_name",
        "broad_sector",
        "roe_percentage",
        "debt_to_equity",
        "pe_ratio",
        "operating_profit_margin_pct",
        "free_cash_flow_cr",
        "dividend_yield_pct",
    ]
    if column in result.columns
]

st.dataframe(
    result[display_columns],
    width="stretch",
    hide_index=True
)

csv = result[display_columns].to_csv(index=False).encode("utf-8")

st.download_button(
    "Download Screening Results (CSV)",
    data=csv,
    file_name="nifty100_screener_results.csv",
    mime="text/csv"
)
