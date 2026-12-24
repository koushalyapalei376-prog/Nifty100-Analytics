
import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard.utils.db import run_query

st.set_page_config(page_title="Market Trends", layout="wide")

st.title("📈 Market Trends")
st.caption("Historical financial and stock market trends across Nifty 100 companies")

# Load stock price history
prices = run_query("""
    SELECT
        sp.company_id,
        c.company_name,
        sp.date,
        sp.close_price,
        sp.volume
    FROM stock_prices sp
    LEFT JOIN companies c
        ON sp.company_id = c.id
    ORDER BY sp.date
""")

# Correct company join if company IDs are ticker strings
if prices.empty:
    prices = run_query("""
        SELECT
            sp.company_id,
            c.company_name,
            sp.date,
            sp.close_price,
            sp.volume
        FROM stock_prices sp
        LEFT JOIN companies c
            ON sp.company_id = c.company_name
        ORDER BY sp.date
    """)

if prices.empty:
    st.warning("No stock price history is available.")
    st.stop()

prices["date"] = pd.to_datetime(prices["date"], errors="coerce")
prices["close_price"] = pd.to_numeric(
    prices["close_price"], errors="coerce"
)
prices["volume"] = pd.to_numeric(
    prices["volume"], errors="coerce"
)

prices = prices.dropna(subset=["date", "close_price"])

if prices.empty:
    st.warning("No valid stock price records found.")
    st.stop()

st.subheader("Stock Price Trend")

company_options = sorted(
    prices["company_name"].dropna().unique().tolist()
)

if not company_options:
    st.warning("Company names could not be matched to stock prices.")
    st.stop()

selected_company = st.selectbox(
    "Select Company",
    company_options
)

company_data = prices[
    prices["company_name"] == selected_company
].sort_values("date")

if company_data.empty:
    st.info("No price history available for this company.")
else:
    latest_price = company_data["close_price"].iloc[-1]
    first_price = company_data["close_price"].iloc[0]

    change_pct = (
        ((latest_price - first_price) / first_price) * 100
        if first_price else 0
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Latest Closing Price", f"₹{latest_price:,.2f}")
    col2.metric("First Closing Price", f"₹{first_price:,.2f}")
    col3.metric("Period Change", f"{change_pct:.2f}%")

    fig = px.line(
        company_data,
        x="date",
        y="close_price",
        title=f"{selected_company} - Historical Closing Price"
    )
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Closing Price (₹)"
    )
    st.plotly_chart(fig, width="stretch")

st.divider()

st.subheader("Trading Volume Trend")

if not company_data.empty:
    volume_data = company_data.dropna(subset=["volume"])

    if not volume_data.empty:
        volume_fig = px.bar(
            volume_data,
            x="date",
            y="volume",
            title=f"{selected_company} - Trading Volume"
        )
        st.plotly_chart(volume_fig, width="stretch")
    else:
        st.info("Trading volume data is unavailable.")

st.divider()

st.subheader("Market-Wide Price Trends")

market_trend = (
    prices.groupby("date", as_index=False)
    .agg(
        average_close_price=("close_price", "mean"),
        companies_tracked=("company_id", "nunique")
    )
)

market_fig = px.line(
    market_trend,
    x="date",
    y="average_close_price",
    title="Average Closing Price Across Available Companies"
)

st.plotly_chart(market_fig, width="stretch")

st.dataframe(
    market_trend.tail(20),
    width="stretch",
    hide_index=True
)
