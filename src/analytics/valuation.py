
import sqlite3
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "db" / "nifty100.db"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "valuation_summary.xlsx"


# --------------------------------------------------
# P/E CLASSIFICATION
# --------------------------------------------------

def classify_pe(pe_ratio):

    if pd.isna(pe_ratio) or pe_ratio <= 0:
        return "Unavailable"

    elif pe_ratio < 15:
        return "Discount"

    elif pe_ratio <= 25:
        return "Fair"

    else:
        return "Caution"


# --------------------------------------------------
# GET LATEST MARKET DATA
# --------------------------------------------------

def get_latest_market_data(connection):

    query = """
        SELECT
            mc.company_id,
            mc.year,
            mc.market_cap_crore,
            mc.enterprise_value_crore,
            mc.pe_ratio,
            mc.pb_ratio,
            mc.ev_ebitda,
            mc.dividend_yield_pct
        FROM market_cap mc
        INNER JOIN (
            SELECT company_id, MAX(year) AS latest_year
            FROM market_cap
            GROUP BY company_id
        ) latest
        ON mc.company_id = latest.company_id
        AND mc.year = latest.latest_year
    """

    return pd.read_sql_query(query, connection)


# --------------------------------------------------
# GET LATEST FINANCIAL RATIOS SAFELY
# --------------------------------------------------

def get_latest_financial_data(connection):

    query = """
        SELECT
            company_id,
            MAX(year) AS latest_year
        FROM financial_ratios
        GROUP BY company_id
    """

    latest_years = pd.read_sql_query(query, connection)

    ratios = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            free_cash_flow_cr,
            earnings_per_share,
            debt_to_equity,
            return_on_equity_pct,
            operating_profit_margin_pct
        FROM financial_ratios
        """,
        connection
    )

    if ratios.empty:
        return pd.DataFrame(columns=[
            "company_id",
            "financial_year",
            "free_cash_flow_cr",
            "fcf_status",
            "earnings_per_share",
            "debt_to_equity",
            "financial_roe_pct",
            "operating_profit_margin_pct",
            "financial_source_records"
        ])

    ratios = ratios.merge(
        latest_years,
        on="company_id",
        how="inner"
    )

    ratios = ratios[
        ratios["year"] == ratios["latest_year"]
    ].copy()

    def summarize_company(group):

        fcf_values = pd.to_numeric(
            group["free_cash_flow_cr"],
            errors="coerce"
        ).dropna().unique()

        if len(fcf_values) == 1:
            fcf = float(fcf_values[0])
            status = "Available"

        elif len(fcf_values) > 1:
            fcf = float("nan")
            status = "Ambiguous"

        else:
            fcf = float("nan")
            status = "Missing"

        return pd.Series({
            "financial_year": group["year"].iloc[0],
            "free_cash_flow_cr": fcf,
            "fcf_status": status,
            "earnings_per_share": group[
                "earnings_per_share"
            ].dropna().iloc[0]
            if group["earnings_per_share"].notna().any()
            else float("nan"),
            "debt_to_equity": group[
                "debt_to_equity"
            ].dropna().iloc[0]
            if group["debt_to_equity"].notna().any()
            else float("nan"),
            "financial_roe_pct": group[
                "return_on_equity_pct"
            ].dropna().iloc[0]
            if group["return_on_equity_pct"].notna().any()
            else float("nan"),
            "operating_profit_margin_pct": group[
                "operating_profit_margin_pct"
            ].dropna().iloc[0]
            if group["operating_profit_margin_pct"].notna().any()
            else float("nan"),
            "financial_source_records": len(group)
        })

    return (
        ratios.groupby("company_id")
        .apply(summarize_company)
        .reset_index()
    )


# --------------------------------------------------
# GENERATE VALUATION SUMMARY
# --------------------------------------------------

def generate_valuation_summary():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with sqlite3.connect(DB_PATH) as connection:

        companies = pd.read_sql_query(
            """
            SELECT
                id AS company_id,
                company_name,
                roe_percentage,
                roce_percentage
            FROM companies
            """,
            connection
        )

        market = get_latest_market_data(connection)

        financial = get_latest_financial_data(connection)

    # Merge company details with market data.
    result = companies.merge(
        market,
        on="company_id",
        how="left",
        validate="one_to_one"
    )

    # Merge duplicate-safe financial data.
    result = result.merge(
        financial,
        on="company_id",
        how="left",
        validate="one_to_one"
    )

    # --------------------------------------------------
    # FCF YIELD
    # --------------------------------------------------

    result["fcf_yield_pct"] = float("nan")

    valid_fcf = (
        result["fcf_status"].eq("Available")
        & result["market_cap_crore"].gt(0)
    )

    result.loc[
        valid_fcf,
        "fcf_yield_pct"
    ] = (
        result.loc[valid_fcf, "free_cash_flow_cr"]
        / result.loc[valid_fcf, "market_cap_crore"]
    ) * 100

    # --------------------------------------------------
    # P/E CLASSIFICATION
    # --------------------------------------------------

    result["pe_valuation_flag"] = (
        result["pe_ratio"].apply(classify_pe)
    )

    # --------------------------------------------------
    # FCF STATUS
    # --------------------------------------------------

    result["fcf_yield_status"] = result["fcf_status"].map({
        "Available": "Calculated",
        "Ambiguous": "Conflicting duplicate records",
        "Missing": "Financial data unavailable"
    })

    # --------------------------------------------------
    # OUTPUT COLUMNS
    # --------------------------------------------------

    columns = [
        "company_id",
        "company_name",
        "year",
        "financial_year",
        "market_cap_crore",
        "enterprise_value_crore",
        "pe_ratio",
        "pe_valuation_flag",
        "pb_ratio",
        "ev_ebitda",
        "dividend_yield_pct",
        "free_cash_flow_cr",
        "fcf_yield_pct",
        "fcf_status",
        "fcf_yield_status",
        "financial_source_records",
        "earnings_per_share",
        "debt_to_equity",
        "financial_roe_pct",
        "operating_profit_margin_pct",
        "roe_percentage",
        "roce_percentage"
    ]

    result = result[columns].sort_values(
        "company_name"
    )

    # --------------------------------------------------
    # EXPORT EXCEL
    # --------------------------------------------------

    with pd.ExcelWriter(
        OUTPUT_FILE,
        engine="openpyxl"
    ) as writer:

        result.to_excel(
            writer,
            index=False,
            sheet_name="Valuation Summary"
        )

        result[
            result["fcf_status"] == "Ambiguous"
        ].to_excel(
            writer,
            index=False,
            sheet_name="Ambiguous FCF"
        )

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print("\nVALUATION REPORT GENERATED SUCCESSFULLY")

    print(f"\nDatabase: {DB_PATH}")
    print(f"Excel file: {OUTPUT_FILE}")

    print(f"\nTotal companies: {len(result)}")

    print("\nP/E Classification:")
    print(
        result["pe_valuation_flag"]
        .value_counts(dropna=False)
    )

    print("\nFCF Status:")
    print(
        result["fcf_status"]
        .value_counts(dropna=False)
    )


if __name__ == "__main__":
    generate_valuation_summary()
