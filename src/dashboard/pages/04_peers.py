
import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard.utils.db import get_peers

st.set_page_config(page_title="Peer Comparison", layout="wide")

st.title("📊 Peer Comparison")
st.caption("Compare companies against their industry peers")

# Get available peer groups from the database
from src.dashboard.utils.db import run_query

groups_df = run_query(
    "SELECT DISTINCT peer_group_name FROM peer_groups ORDER BY peer_group_name"
)

if groups_df.empty:
    st.warning("No peer groups available.")
    st.stop()

group_names = groups_df["peer_group_name"].dropna().tolist()

selected_group = st.selectbox(
    "Select Peer Group",
    group_names
)

peers = get_peers(selected_group)

if peers.empty:
    st.info("No companies found in this peer group.")
    st.stop()

st.subheader(f"Companies in {selected_group}")

st.metric("Number of Companies", len(peers))

# Show peer comparison table
st.dataframe(
    peers,
    width="stretch",
    hide_index=True
)

st.divider()

# Select metrics for comparison
st.subheader("Financial KPI Comparison")

metric_options = [
    "return_on_equity_pct",
    "debt_to_equity",
    "net_profit_margin_pct",
    "operating_profit_margin_pct",
    "interest_coverage",
    "asset_turnover",
    "pe_ratio",
    "pb_ratio",
]

available_metrics = [
    metric for metric in metric_options
    if metric in peers.columns
]

if available_metrics:
    selected_metrics = st.multiselect(
        "Choose metrics",
        available_metrics,
        default=available_metrics[:4]
    )

    if selected_metrics:
        st.dataframe(
            peers[["company_name"] + selected_metrics],
            width="stretch",
            hide_index=True
        )

        # Radar chart
        radar_data = peers[["company_name"] + selected_metrics].copy()

        for metric in selected_metrics:
            radar_data[metric] = pd.to_numeric(
                radar_data[metric], errors="coerce"
            )

        radar_data = radar_data.dropna(
            subset=selected_metrics,
            how="all"
        )

        if not radar_data.empty:
            radar_long = radar_data.melt(
                id_vars="company_name",
                value_vars=selected_metrics,
                var_name="Metric",
                value_name="Value"
            )

            fig = px.line_polar(
                radar_long,
                r="Value",
                theta="Metric",
                color="company_name",
                line_close=True,
                title="Peer Financial Comparison"
            )

            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Not enough financial data for radar chart.")
else:
    st.info("No comparable financial metrics found.")

st.divider()

# Peer group summary
st.subheader("Peer Group Summary")

numeric_columns = peers.select_dtypes(include="number").columns

if len(numeric_columns) > 0:
    st.dataframe(
        peers[numeric_columns].median().to_frame("Median").reset_index(
            names="Metric"
        ),
        width="stretch",
        hide_index=True
    )
else:
    st.info("No numeric metrics available.")
