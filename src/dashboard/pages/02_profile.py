import pandas as pd
import streamlit as st
import plotly.express as px

from src.dashboard.utils.db import (
    get_companies,
    get_ratios,
    get_pl,
    get_bs,
    get_cf,
    run_query,
)

st.set_page_config(page_title="Company Profile", layout="wide")

st.title("Company Profile")
st.caption("Detailed financial analysis of Nifty 100 companies")

companies = get_companies()

if companies.empty:
    st.warning("No company records found.")
    st.stop()

company_names = sorted(companies["company_name"].dropna().unique())

selected_company = st.selectbox(
    "Search and select a company",
    company_names
)

company = companies.loc[
    companies["company_name"] == selected_company
].iloc[0]

ticker = str(company["company_id"])

st.subheader(selected_company)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Sector", company["broad_sector"] or "N/A")

with col2:
    roe = company["roe_percentage"]
    st.metric("ROE", f"{roe:.2f}%" if pd.notna(roe) else "N/A")

with col3:
    roce = company["roce_percentage"]
    st.metric("ROCE", f"{roce:.2f}%" if pd.notna(roce) else "N/A")

st.divider()

pl = get_pl(ticker)
ratios = get_ratios(ticker)
bs = get_bs(ticker)
cf = get_cf(ticker)

st.subheader("Company Overview")
st.write(company["about_company"] or "Description unavailable.")

st.subheader("Revenue and Net Profit Trends")

if not pl.empty:
    pl = pl.sort_values("year")

    left, right = st.columns(2)

    with left:
        fig = px.line(
            pl, x="year", y="sales",
            markers=True, title="Revenue Trend"
        )
        st.plotly_chart(fig, width="stretch")

    with right:
        fig = px.line(
            pl, x="year", y="net_profit",
            markers=True, title="Net Profit Trend"
        )
        st.plotly_chart(fig, width="stretch")
else:
    st.info("Profit and Loss data unavailable.")

st.subheader("ROE Trend")

if not ratios.empty and "return_on_equity_pct" in ratios.columns:
    ratios = ratios.sort_values("year")
    fig = px.line(
        ratios,
        x="year",
        y="return_on_equity_pct",
        markers=True,
        title="Return on Equity"
    )
    st.plotly_chart(fig, width="stretch")
else:
    st.info("ROE trend data unavailable.")

st.subheader("Balance Sheet")
if not bs.empty:
    st.dataframe(bs, width="stretch", hide_index=True)
else:
    st.info("Balance Sheet data unavailable.")

st.subheader("Cash Flow")
if not cf.empty:
    st.dataframe(cf, width="stretch", hide_index=True)
else:
    st.info("Cash Flow data unavailable.")

st.subheader("Company Pros and Cons")

pros_cons = run_query(
    "SELECT pros, cons FROM prosandcons WHERE company_id = ?",
    (ticker,)
)

if not pros_cons.empty:
    for _, row in pros_cons.iterrows():
        left, right = st.columns(2)
        with left:
            st.markdown("**Pros**")
            st.write(row["pros"] or "Not available")
        with right:
            st.markdown("**Cons**")
            st.write(row["cons"] or "Not available")
else:
    st.info("Pros and cons data unavailable.")

st.subheader("Company Links")

if company["website"]:
    st.markdown(f"[Official Website]({company['website']})")

if company["nse_profile"]:
    st.markdown(f"[NSE Profile]({company['nse_profile']})")

if company["bse_profile"]:
    st.markdown(f"[BSE Profile]({company['bse_profile']})")
