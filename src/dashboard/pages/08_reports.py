
import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Nifty 100 Reports",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Nifty 100 Reports")
st.write("Company reports and financial valuation analysis.")

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[3]

DB_PATH = BASE_DIR / "db" / "nifty100.db"
OUTPUT_DIR = BASE_DIR / "output"

VALUATION_FILE = OUTPUT_DIR / "valuation_summary.xlsx"


# --------------------------------------------------
# COMPANY DIRECTORY
# --------------------------------------------------

st.header("Company Directory")

if DB_PATH.exists():

    with sqlite3.connect(DB_PATH) as conn:

        companies = pd.read_sql_query(
            """
            SELECT
                id,
                company_name,
                website,
                nse_profile,
                bse_profile
            FROM companies
            ORDER BY company_name
            """,
            conn
        )

    st.dataframe(
        companies,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="Download Nifty 100 Company Directory",
        data=companies.to_csv(index=False).encode("utf-8"),
        file_name="nifty100_company_directory.csv",
        mime="text/csv"
    )

else:
    st.error("Database file not found.")


# --------------------------------------------------
# VALUATION ANALYSIS REPORT
# --------------------------------------------------

st.divider()

st.header("📊 Valuation Analysis Report")

if VALUATION_FILE.exists():

    try:

        valuation_data = pd.read_excel(
            VALUATION_FILE,
            sheet_name="Valuation Summary"
        )

        st.success("Valuation summary is ready.")

        # KPI METRICS

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Companies Analysed",
                valuation_data["company_id"].nunique()
            )

        with col2:
            st.metric(
                "Discount Valuation",
                (valuation_data["pe_valuation_flag"] == "Discount").sum()
            )

        with col3:
            st.metric(
                "Caution Valuation",
                (valuation_data["pe_valuation_flag"] == "Caution").sum()
            )

        # VALUATION TABLE

        st.subheader("Company-wise Valuation Summary")

        st.dataframe(
            valuation_data,
            use_container_width=True,
            hide_index=True
        )

        # DOWNLOAD EXCEL

        with open(VALUATION_FILE, "rb") as file:

            st.download_button(
                label="Download Valuation Summary (Excel)",
                data=file.read(),
                file_name="valuation_summary.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        # FCF ANALYSIS

        st.subheader("Free Cash Flow Analysis")

        if "fcf_status" in valuation_data.columns:

            st.bar_chart(
                valuation_data["fcf_status"].value_counts()
            )

        # P/E ANALYSIS

        st.subheader("P/E Valuation Distribution")

        st.bar_chart(
            valuation_data["pe_valuation_flag"].value_counts()
        )

    except Exception as error:

        st.error(
            f"Unable to load valuation report: {error}"
        )

else:

    st.warning(
        "Valuation report not found. "
        "Please generate it using the valuation analytics module."
    )

    st.code(
        "python src\\analytics\\valuation.py",
        language="powershell"
    )


# --------------------------------------------------
# PAGE FOOTER
# --------------------------------------------------

st.divider()

st.success("Reports page loaded successfully.")
