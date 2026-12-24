
import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard.utils.db import get_sectors, get_companies

st.set_page_config(page_title="Sector Analysis", layout="wide")

st.title("🏢 Sector Analysis")
st.caption("Explore Nifty 100 companies by sector and market capitalization")

sectors = get_sectors()
companies = get_companies()

if sectors.empty:
    st.warning("No sector data available.")
    st.stop()

st.subheader("Sector Overview")

sector_summary = (
    sectors.groupby("broad_sector", as_index=False)
    .agg(
        company_count=("company_id", "nunique"),
        total_index_weight=("index_weight_pct", "sum")
    )
)

col1, col2, col3 = st.columns(3)

col1.metric("Total Sectors", sector_summary["broad_sector"].nunique())
col2.metric("Total Companies", sectors["company_id"].nunique())
col3.metric(
    "Market Cap Categories",
    sectors["market_cap_category"].nunique()
)

st.divider()

st.subheader("Sector Distribution")

fig = px.pie(
    sector_summary,
    names="broad_sector",
    values="company_count",
    hole=0.45,
    title="Companies by Sector"
)

st.plotly_chart(fig, width="stretch")

st.divider()

st.subheader("Sector Market Capitalization Bubble Chart")

if not companies.empty and "market_cap_category" in companies.columns:
    bubble_data = sectors.merge(
        companies[["company_id", "company_name"]],
        on="company_id",
        how="left"
    )

    bubble_data["index_weight_pct"] = pd.to_numeric(
        bubble_data["index_weight_pct"], errors="coerce"
    )

    bubble_data = bubble_data.dropna(
        subset=["broad_sector", "index_weight_pct"]
    )

    if not bubble_data.empty:
        bubble_fig = px.scatter(
            bubble_data,
            x="broad_sector",
            y="index_weight_pct",
            size="index_weight_pct",
            color="market_cap_category",
            hover_name="company_name_x",
            title="Sector Index Weight by Company",
            size_max=45
        )

        st.plotly_chart(bubble_fig, width="stretch")
    else:
        st.info("Insufficient data for bubble chart.")
else:
    st.info("Company market capitalization details are unavailable.")

st.divider()

st.subheader("Sector-wise Financial Comparison")

if not companies.empty:
    sector_financials = sectors.merge(
        companies[["company_id", "company_name", "roe_percentage", "roce_percentage"]],
        on="company_id",
        how="left"
    )

    sector_financials["roe_percentage"] = pd.to_numeric(
        sector_financials["roe_percentage"], errors="coerce"
    )

    sector_financials["roce_percentage"] = pd.to_numeric(
        sector_financials["roce_percentage"], errors="coerce"
    )

    median_summary = (
        sector_financials.groupby("broad_sector", as_index=False)
        .agg(
            median_roe=("roe_percentage", "median"),
            median_roce=("roce_percentage", "median")
        )
    )

    comparison_fig = px.bar(
        median_summary,
        x="broad_sector",
        y=["median_roe", "median_roce"],
        barmode="group",
        title="Median ROE and ROCE by Sector"
    )

    st.plotly_chart(comparison_fig, width="stretch")

    st.dataframe(
        median_summary,
        width="stretch",
        hide_index=True
    )

st.divider()

st.subheader("Sector Company Directory")

selected_sector = st.selectbox(
    "Choose a sector",
    sorted(sectors["broad_sector"].dropna().unique())
)

sector_companies = sectors[
    sectors["broad_sector"] == selected_sector
].merge(
    companies[["company_id", "company_name", "roe_percentage", "roce_percentage"]],
    on="company_id",
    how="left"
)

st.dataframe(
    sector_companies,
    width="stretch",
    hide_index=True
)
