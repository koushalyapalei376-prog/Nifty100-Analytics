
import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard.utils.db import run_query

st.set_page_config(page_title="Capital Allocation", layout="wide")

st.title("💰 Capital Allocation Analysis")
st.caption("Explore assets, debt, equity and capital allocation patterns")

# Load balance sheet and company details
data = run_query("""
    SELECT
        b.company_id,
        c.company_name,
        b.year,
        b.equity_capital,
        b.reserves,
        b.borrowings,
        b.other_liabilities,
        b.total_liabilities,
        b.fixed_assets,
        b.cwip,
        b.investments,
        b.other_asset,
        b.total_assets
    FROM balancesheet b
    LEFT JOIN companies c
        ON b.company_id = c.id
""")

if data.empty:
    st.warning("No balance sheet data available.")
    st.stop()

# Convert financial columns to numeric
financial_columns = [
    "equity_capital",
    "reserves",
    "borrowings",
    "other_liabilities",
    "total_liabilities",
    "fixed_assets",
    "cwip",
    "investments",
    "other_asset",
    "total_assets"
]

for column in financial_columns:
    data[column] = pd.to_numeric(data[column], errors="coerce")

data["year"] = pd.to_numeric(data["year"], errors="coerce")

# Latest available year for each company
latest_data = (
    data.sort_values("year")
    .groupby("company_id", as_index=False)
    .tail(1)
    .copy()
)

# Keep only companies matched with the company directory
matched_data = latest_data[
    latest_data["company_name"].notna()
].copy()

st.subheader("Capital Allocation Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Companies with Balance Sheet Data",
    matched_data["company_id"].nunique()
)

col2.metric(
    "Total Assets",
    f"₹{matched_data['total_assets'].sum():,.2f} Cr"
)

col3.metric(
    "Total Borrowings",
    f"₹{matched_data['borrowings'].sum():,.2f} Cr"
)

if len(matched_data) < len(latest_data):
    st.info(
        f"{len(latest_data) - len(matched_data)} unmatched "
        "company IDs are excluded from the company-level charts."
    )

st.divider()

# Company selection
company_options = sorted(
    matched_data["company_name"].dropna().unique().tolist()
)

if not company_options:
    st.warning("Company names are unavailable.")
    st.stop()

selected_company = st.selectbox(
    "Select Company",
    company_options
)

company_data = matched_data[
    matched_data["company_name"] == selected_company
]

if not company_data.empty:
    company = company_data.iloc[0]

    st.subheader(f"{selected_company} - Capital Structure")

    # Eight capital allocation patterns
    patterns = {
        "Equity Capital": "equity_capital",
        "Reserves": "reserves",
        "Borrowings": "borrowings",
        "Other Liabilities": "other_liabilities",
        "Fixed Assets": "fixed_assets",
        "Capital Work in Progress": "cwip",
        "Investments": "investments",
        "Other Assets": "other_asset"
    }

    allocation = pd.DataFrame({
        "Allocation": list(patterns.keys()),
        "Amount": [
            company[column]
            for column in patterns.values()
        ]
    })

    allocation["Amount"] = allocation["Amount"].fillna(0)
    allocation = allocation[allocation["Amount"] > 0]

    if not allocation.empty:
        treemap_fig = px.treemap(
            allocation,
            path=["Allocation"],
            values="Amount",
            title="Capital Allocation Treemap"
        )

        st.plotly_chart(treemap_fig, width="stretch")
    else:
        st.info("No positive capital allocation values available.")

    st.dataframe(
        allocation,
        width="stretch",
        hide_index=True
    )

st.divider()

# Compare companies
st.subheader("Company-wise Asset and Debt Comparison")

comparison = matched_data[
    ["company_name", "total_assets", "borrowings", "reserves"]
].dropna(subset=["company_name", "total_assets", "borrowings"])

if not comparison.empty:
    comparison_fig = px.scatter(
        comparison,
        x="borrowings",
        y="total_assets",
        size="reserves",
        hover_name="company_name",
        title="Assets vs Borrowings",
        labels={
            "borrowings": "Borrowings (₹ Cr)",
            "total_assets": "Total Assets (₹ Cr)",
            "reserves": "Reserves (₹ Cr)"
        }
    )

    st.plotly_chart(comparison_fig, width="stretch")
else:
    st.info("No company comparison data available.")

st.divider()

st.subheader("Capital Allocation Data")

st.dataframe(
    matched_data,
    width="stretch",
    hide_index=True
)

st.download_button(
    "Download Capital Allocation CSV",
    data=matched_data.to_csv(index=False).encode("utf-8"),
    file_name="capital_allocation.csv",
    mime="text/csv"
)
