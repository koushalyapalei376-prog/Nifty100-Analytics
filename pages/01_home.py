import streamlit as st
import plotly.express as px
import pandas as pd

from src.dashboard.utils.db import (
    get_companies,
    get_ratios,
)

st.set_page_config(page_title="Home | Nifty 100 Analytics", layout="wide")

st.title("🏠 Nifty 100 – Home Dashboard")
st.caption("Financial Intelligence Platform")

companies = get_companies()

if companies.empty:
    st.warning("No company data available.")
    st.stop()

# KPI cards
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Companies", len(companies))

with col2:
    st.metric("Total Sectors", companies["broad_sector"].nunique())

with col3:
    st.metric(
        "Companies with ROE",
        companies["roe_percentage"].notna().sum()
    )

st.divider()

# Sector distribution
st.subheader("Sector Distribution")

sector_counts = (
    companies["broad_sector"]
    .fillna("Unknown")
    .value_counts()
    .reset_index()
)

sector_counts.columns = ["Sector", "Companies"]

fig = px.pie(
    sector_counts,
    names="Sector",
    values="Companies",
    hole=0.45,
    title="Companies by Sector"
)

st.plotly_chart(fig, width="stretch")

st.divider()

# Top 5 companies by ROE
st.subheader("Top 5 Companies by ROE")

top_companies = companies.dropna(subset=["roe_percentage"]).copy()

top_companies = top_companies.sort_values(
    "roe_percentage",
    ascending=False
).head(5)

st.dataframe(
    top_companies[
        ["company_name", "broad_sector", "roe_percentage"]
    ],
    width="stretch",
    hide_index=True
)

st.divider()

# Company directory
st.subheader("Company Directory")

search = st.text_input("Search company name")

filtered = companies[
    companies["company_name"].str.contains(
        search,
        case=False,
        na=False
    )
]

st.dataframe(filtered, width="stretch", hide_index=True)