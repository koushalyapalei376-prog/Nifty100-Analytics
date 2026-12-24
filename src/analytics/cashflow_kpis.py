
import sqlite3
from pathlib import Path

import pandas as pd


# ==================================================
# CONFIGURATION
# ==================================================

DB_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output")

INTELLIGENCE_FILE = OUTPUT_DIR / "cashflow_intelligence.xlsx"
DISTRESS_FILE = OUTPUT_DIR / "distress_alerts.csv"
AUDIT_FILE = OUTPUT_DIR / "cashflow_data_quality_audit.csv"

LOOKBACK_YEARS = 5


# ==================================================
# DATA LOADING
# ==================================================

def load_table(connection, table):
    df = pd.read_sql_query(
        f"SELECT * FROM {table}",
        connection
    )

    # Remove missing values before converting year to text.
    df = df.dropna(subset=["company_id", "year"]).copy()

    # Preserve TTM and original period labels.
    df["year"] = df["year"].astype(str).str.strip()

    df = df[df["year"] != ""].copy()

    return df


def numeric_conversion(df, columns):
    for column in columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    return df


def prepare_annual_data(df):
    """
    Prepare calendar-year records for calculations.
    TTM remains included in the duplicate audit,
    but is excluded from annual calculations.
    """

    result = df.copy()

    result["year_num"] = pd.to_numeric(
        result["year"],
        errors="coerce"
    )

    result = result.dropna(subset=["year_num"]).copy()

    result["year_num"] = result["year_num"].astype(int)

    return result


# ==================================================
# DUPLICATE AUDIT
# ==================================================

def resolve_duplicates(df, table_name, comparison_columns, audit):

    df = df.copy()

    df["year"] = df["year"].astype(str).str.strip()

    groups = df.groupby(
        ["company_id", "year"],
        dropna=False,
        sort=False
    )

    keep_indices = []

    for (company_id, year), group in groups:

        if len(group) == 1:
            keep_indices.append(group.index[0])
            continue

        unique_values = group[
            comparison_columns
        ].drop_duplicates()

        if len(unique_values) == 1:

            keep_indices.append(group.index[0])

            audit.append({
                "table_name": table_name,
                "company_id": company_id,
                "year": year,
                "records_found": len(group),
                "action": "IDENTICAL_DUPLICATES_DEDUPLICATED",
                "reason": "Relevant financial values are identical."
            })

        else:

            audit.append({
                "table_name": table_name,
                "company_id": company_id,
                "year": year,
                "records_found": len(group),
                "action": "CONFLICTING_GROUP_EXCLUDED",
                "reason": (
                    "Relevant financial values differ; "
                    "reporting basis is unverified."
                )
            })

    return df.loc[keep_indices].copy()


# ==================================================
# COMPANY CASH FLOW CALCULATIONS
# ==================================================

def calculate_company_metrics(
    company_id,
    cashflow_df,
    pnl_df,
    balance_df
):

    cf = cashflow_df[
        cashflow_df["company_id"] == company_id
    ].sort_values("year_num")

    pnl = pnl_df[
        pnl_df["company_id"] == company_id
    ].sort_values("year_num")

    bs = balance_df[
        balance_df["company_id"] == company_id
    ].sort_values("year_num")

    result = {
        "company_id": company_id,
        "cfo_pat_5y_average": None,
        "cfo_pat_years_used": 0,
        "cashflow_quality": "Insufficient Data",
        "capex_intensity_5y_average_pct": None,
        "capex_years_used": 0,
        "capex_classification": "Insufficient Data",
        "latest_cfo": None,
        "latest_cff": None,
        "latest_cashflow_year": None,
        "latest_borrowings": None,
        "deleveraging_status": "Not Assessed",
        "deleveraging_year": None
    }

    # ----------------------------------------------
    # Match annual cash flow with P&L
    # ----------------------------------------------

    merged = cf.merge(
        pnl[["year_num", "sales", "net_profit"]],
        on="year_num",
        how="inner",
        validate="one_to_one"
    )

    recent = merged.sort_values(
        "year_num"
    ).tail(LOOKBACK_YEARS)

    # ----------------------------------------------
    # CFO / PAT
    # ----------------------------------------------

    valid_pat = recent[
        recent["net_profit"].notna()
        & (recent["net_profit"] > 0)
        & recent["operating_activity"].notna()
    ].copy()

    if not valid_pat.empty:

        valid_pat["cfo_pat"] = (
            valid_pat["operating_activity"]
            / valid_pat["net_profit"]
        )

        average_ratio = valid_pat["cfo_pat"].mean()

        result["cfo_pat_5y_average"] = round(
            float(average_ratio), 3
        )

        result["cfo_pat_years_used"] = len(valid_pat)

        if average_ratio > 1:
            result["cashflow_quality"] = "High Quality"

        elif average_ratio >= 0.5:
            result["cashflow_quality"] = "Moderate"

        else:
            result["cashflow_quality"] = "Accrual Risk"

    # ----------------------------------------------
    # INVESTING ACTIVITY / SALES PROXY
    # ----------------------------------------------

    valid_sales = recent[
        recent["sales"].notna()
        & (recent["sales"] > 0)
        & recent["investing_activity"].notna()
    ].copy()

    if not valid_sales.empty:

        valid_sales["capex_intensity"] = (
            valid_sales["investing_activity"].abs()
            / valid_sales["sales"]
        ) * 100

        average_capex = valid_sales[
            "capex_intensity"
        ].mean()

        result["capex_intensity_5y_average_pct"] = round(
            float(average_capex), 2
        )

        result["capex_years_used"] = len(valid_sales)

        if average_capex < 3:
            result["capex_classification"] = "Asset Light"

        elif average_capex <= 8:
            result["capex_classification"] = "Moderate"

        else:
            result["capex_classification"] = "Capital Intensive"

    # ----------------------------------------------
    # LATEST CASH FLOW
    # ----------------------------------------------

    if not cf.empty:

        latest = cf.iloc[-1]

        result["latest_cfo"] = latest["operating_activity"]
        result["latest_cff"] = latest["financing_activity"]
        result["latest_cashflow_year"] = int(
            latest["year_num"]
        )

    # ----------------------------------------------
    # LATEST BORROWINGS
    # ----------------------------------------------

    if not bs.empty:

        latest_bs = bs.iloc[-1]

        result["latest_borrowings"] = latest_bs["borrowings"]

    # ----------------------------------------------
    # DELEVERAGING
    # ----------------------------------------------

    if not cf.empty and not bs.empty:

        cf_by_year = cf.set_index("year_num")
        bs_by_year = bs.set_index("year_num")

        for year in sorted(
            cf_by_year.index,
            reverse=True
        ):

            previous_year = year - 1

            if (
                year in bs_by_year.index
                and previous_year in bs_by_year.index
            ):

                cff = cf_by_year.loc[
                    year, "financing_activity"
                ]

                current_debt = bs_by_year.loc[
                    year, "borrowings"
                ]

                previous_debt = bs_by_year.loc[
                    previous_year, "borrowings"
                ]

                if (
                    pd.notna(cff)
                    and pd.notna(current_debt)
                    and pd.notna(previous_debt)
                    and cff < 0
                    and current_debt < previous_debt
                ):

                    result["deleveraging_status"] = "Yes"
                    result["deleveraging_year"] = int(year)

                    break

        if result["deleveraging_status"] != "Yes":
            result["deleveraging_status"] = (
                "No qualifying year found"
            )

    return result


# ==================================================
# DISTRESS ALERTS
# ==================================================

def generate_distress_alerts(cashflow_df):

    alerts = []

    for _, row in cashflow_df.iterrows():

        cfo = row["operating_activity"]
        cff = row["financing_activity"]

        if pd.notna(cfo) and pd.notna(cff):

            if cfo < 0 and cff > 0:

                alerts.append({
                    "company_id": row["company_id"],
                    "year": int(row["year_num"]),
                    "cfo": cfo,
                    "cff": cff,
                    "alert": "Negative CFO with positive CFF",
                    "risk_note": (
                        "Operating cash outflow coincides "
                        "with positive financing cash flow."
                    )
                })

    return pd.DataFrame(alerts)


# ==================================================
# MAIN EXECUTION
# ==================================================

def main():

    print("Starting Cash Flow Intelligence...", flush=True)

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    audit = []

    # ----------------------------------------------
    # LOAD DATABASE
    # ----------------------------------------------

    with sqlite3.connect(DB_PATH) as connection:

        companies = pd.read_sql_query(
            """
            SELECT id AS company_id, company_name
            FROM companies
            """,
            connection
        )

        cashflow = load_table(connection, "cashflow")
        pnl = load_table(connection, "profitandloss")
        balance = load_table(connection, "balancesheet")

    # ----------------------------------------------
    # CONVERT FINANCIAL COLUMNS
    # ----------------------------------------------

    cashflow = numeric_conversion(
        cashflow,
        [
            "operating_activity",
            "investing_activity",
            "financing_activity",
            "net_cash_flow"
        ]
    )

    pnl = numeric_conversion(
        pnl,
        [
            "sales",
            "net_profit",
            "operating_profit"
        ]
    )

    balance = numeric_conversion(
        balance,
        [
            "borrowings",
            "total_assets",
            "total_liabilities"
        ]
    )

    # ----------------------------------------------
    # AUDIT AND RESOLVE DUPLICATES
    # ----------------------------------------------

    cashflow = resolve_duplicates(
        cashflow,
        "cashflow",
        [
            "operating_activity",
            "investing_activity",
            "financing_activity",
            "net_cash_flow"
        ],
        audit
    )

    pnl = resolve_duplicates(
        pnl,
        "profitandloss",
        [
            "sales",
            "net_profit",
            "operating_profit"
        ],
        audit
    )

    balance = resolve_duplicates(
        balance,
        "balancesheet",
        [
            "borrowings",
            "total_assets",
            "total_liabilities"
        ],
        audit
    )

    audit_df = pd.DataFrame(audit)

    # ----------------------------------------------
    # VALIDATE DUPLICATE REMOVAL
    # ----------------------------------------------

    for name, df in [
        ("cashflow", cashflow),
        ("profitandloss", pnl),
        ("balancesheet", balance)
    ]:

        if df.duplicated(
            ["company_id", "year"]
        ).any():

            raise ValueError(
                f"Duplicate records remain in {name}."
            )

    # ----------------------------------------------
    # PREPARE ANNUAL DATA
    # ----------------------------------------------

    cashflow = prepare_annual_data(cashflow)
    pnl = prepare_annual_data(pnl)
    balance = prepare_annual_data(balance)

    cashflow = cashflow.sort_values(
        ["company_id", "year_num"]
    )

    pnl = pnl.sort_values(
        ["company_id", "year_num"]
    )

    balance = balance.sort_values(
        ["company_id", "year_num"]
    )

    # ----------------------------------------------
    # ANALYSE ALL COMPANIES
    # ----------------------------------------------

    results = []

    for company_id in companies["company_id"]:

        metrics = calculate_company_metrics(
            company_id,
            cashflow,
            pnl,
            balance
        )

        results.append(metrics)

    intelligence = pd.DataFrame(results)

    intelligence = companies.merge(
        intelligence,
        on="company_id",
        how="left",
        validate="one_to_one"
    )

    # ----------------------------------------------
    # DISTRESS ANALYSIS
    # ----------------------------------------------

    distress = generate_distress_alerts(cashflow)

    # ----------------------------------------------
    # EXPORT FILES
    # ----------------------------------------------

    intelligence.to_excel(
        INTELLIGENCE_FILE,
        index=False,
        sheet_name="Cash Flow Intelligence"
    )

    distress.to_csv(
        DISTRESS_FILE,
        index=False
    )

    audit_df.to_csv(
        AUDIT_FILE,
        index=False
    )

    # ----------------------------------------------
    # EXECUTION SUMMARY
    # ----------------------------------------------

    print("\nCASH FLOW INTELLIGENCE COMPLETED")

    print("Companies:", len(intelligence))

    print(
        "High Quality:",
        (intelligence["cashflow_quality"] == "High Quality").sum()
    )

    print(
        "Moderate:",
        (intelligence["cashflow_quality"] == "Moderate").sum()
    )

    print(
        "Accrual Risk:",
        (intelligence["cashflow_quality"] == "Accrual Risk").sum()
    )

    print(
        "Insufficient CFO/PAT data:",
        (intelligence["cashflow_quality"] == "Insufficient Data").sum()
    )

    print("Distress alerts:", len(distress))

    print(
        "Deleveraging companies:",
        (intelligence["deleveraging_status"] == "Yes").sum()
    )

    print("Audit records:", len(audit_df))

    print("\nAUDIT GROUPS BY TABLE:")

    print(
        audit_df.groupby("table_name").size().to_string()
    )

    print("\nGENERATED FILES:")
    print(INTELLIGENCE_FILE)
    print(DISTRESS_FILE)
    print(AUDIT_FILE)

    # ----------------------------------------------
    # FINAL VALIDATION
    # ----------------------------------------------

    if len(intelligence) != len(companies):
        raise RuntimeError(
            "Company coverage validation failed."
        )

    if intelligence["company_id"].duplicated().any():
        raise RuntimeError(
            "Duplicate companies found in output."
        )

    expected_groups = {
        "cashflow": 35,
        "profitandloss": 13,
        "balancesheet": 133
    }

    actual_groups = (
        audit_df.groupby("table_name").size().to_dict()
    )

    if actual_groups != expected_groups:
        raise RuntimeError(
            f"Audit mismatch. Expected {expected_groups}, "
            f"found {actual_groups}"
        )

    print("\nAll company coverage and audit checks passed.")


if __name__ == "__main__":
    main()
