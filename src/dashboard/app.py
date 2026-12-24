
import streamlit as st
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.dashboard.utils.db import get_companies

st.set_page_config(
    page_title="Nifty 100 Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("Nifty 100 Financial Analytics")
st.caption("Financial Intelligence Platform")

companies = get_companies()

st.sidebar.title("Navigation")
st.sidebar.info("Select a screen from the pages menu.")

if companies.empty:
    st.warning("No company records found in the database.")
else:
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Companies", len(companies))

    with col2:
        st.metric(
            "Total Sectors",
            companies["broad_sector"].nunique()
        )

    with col3:
        st.metric(
            "Companies with ROE",
            companies["roe_percentage"].notna().sum()
        )

    st.subheader("Company Directory")
    st.dataframe(companies, width="stretch")

st.success("Dashboard application loaded successfully.")
