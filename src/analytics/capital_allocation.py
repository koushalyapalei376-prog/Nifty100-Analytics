
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook


# ---------------------------------------------------------
# PATHS
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"

INTELLIGENCE_FILE = OUTPUT_DIR / "cashflow_intelligence.xlsx"
DETAIL_FILE = OUTPUT_DIR / "capital_allocation_analysis.xlsx"
CHANGES_FILE = OUTPUT_DIR / "pattern_changes.csv"
AUDIT_FILE = OUTPUT_DIR / "capital_allocation_data_quality_audit.csv"

KEYS = ["company_id", "year"]

PATTERNS = [
    "Growth Investing",
    "Debt Reduction",
    "Shareholder Returns",
    "Asset Expansion",
    "Cash Conservation",
    "Acquisition / Investment Focus",
    "Capital Restructuring",
    "Balanced Allocation",
]


# ---------------------------------------------------------
# DATABASE LOADING AND DUPLICATE AUDIT
# ---------------------------------------------------------

def load_and_clean_table(conn, table, metric_columns):

    df = pd.read_sql_query(
        f"SELECT * FROM {table}",
        conn
    )

    # Preserve original year labels for duplicate auditing.
    # This ensures non-numeric periods such as TTM are audited.
    df["year_label"] = (
        df["year"]
        .astype(str)
        .str.strip()
    )

    numeric_year = pd.to_numeric(
        df["year_label"],
        errors="coerce"
    )

    # Normalize numeric year labels so 2024 and 2024.0
    # are treated as the same company-year.
    df["audit_year"] = df["year_label"]

    numeric_mask = numeric_year.notna()

    df.loc[numeric_mask, "audit_year"] = (
        numeric_year.loc[numeric_mask]
        .astype(int)
        .astype(str)
    )

    for col in metric_columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    audit_records = []

    # Audit every duplicate group using original year labels,
    # including TTM and other non-numeric periods.
    for (company_id, year), group in df.groupby(
        ["company_id", "audit_year"],
        dropna=False
    ):

        if len(group) <= 1:
            continue

        unique_values = group[metric_columns].drop_duplicates()

        if len(unique_values) == 1:
            status = "Identical duplicates - one retained"
        else:
            status = "Conflicting duplicates - excluded"

        audit_records.append({
            "table_name": table,
            "company_id": company_id,
            "year": year,
            "duplicate_rows": len(group),
            "status": status,
        })

    # Annual capital allocation calculations use numeric years only.
    # TTM remains in the audit but is not included in annual analysis.
    annual_df = df.loc[numeric_mask].copy()

    annual_df["year"] = (
        numeric_year.loc[numeric_mask]
        .astype(int)
    )

    annual_df = annual_df.dropna(
        subset=["company_id", "year"]
    )

    clean_records = []

    for (company_id, year), group in annual_df.groupby(KEYS):

        if len(group) == 1:
            clean_records.append(group.iloc[0])
            continue

        unique_values = group[metric_columns].drop_duplicates()

        if len(unique_values) == 1:
            clean_records.append(group.iloc[0])

    if clean_records:
        clean_df = pd.DataFrame(
            clean_records
        ).reset_index(drop=True)
    else:
        clean_df = pd.DataFrame(
            columns=annual_df.columns
        )

    clean_df = clean_df.drop(
        columns=["year_label", "audit_year"],
        errors="ignore"
    )

    return clean_df, audit_records


# ---------------------------------------------------------
# CAPITAL ALLOCATION CLASSIFICATION
# ---------------------------------------------------------

def safe_number(value, default=0.0):

    if pd.isna(value):
        return default

    return float(value)


def classify_pattern(row):

    cfo = safe_number(row.get("operating_activity"))
    investing = safe_number(row.get("investing_activity"))
    cff = safe_number(row.get("financing_activity"))

    borrowings = safe_number(row.get("borrowings"))
    previous_borrowings = safe_number(row.get("previous_borrowings"))

    fixed_assets = safe_number(row.get("fixed_assets"))
    previous_fixed_assets = safe_number(row.get("previous_fixed_assets"))

    cwip = safe_number(row.get("cwip"))
    previous_cwip = safe_number(row.get("previous_cwip"))

    investments = safe_number(row.get("investments"))
    previous_investments = safe_number(row.get("previous_investments"))

    sales = safe_number(row.get("sales"))
    payout = safe_number(row.get("dividend_payout"))

    investment_intensity = (
        abs(investing) / abs(sales) * 100
        if sales > 0 else 0
    )

    previous_assets = previous_fixed_assets + previous_cwip
    current_assets = fixed_assets + cwip

    asset_growth = (
        (current_assets - previous_assets) / abs(previous_assets) * 100
        if previous_assets > 0 else 0
    )

    investment_growth = (
        (investments - previous_investments)
        / abs(previous_investments) * 100
        if previous_investments > 0 else 0
    )

    debt_change = borrowings - previous_borrowings

    # 1. Capital Restructuring
    if (cfo < 0 and cff > 0) or (
        cff > 0
        and debt_change > 0
        and previous_borrowings > 0
        and debt_change / previous_borrowings >= 0.15
    ):
        return "Capital Restructuring", 85

    # 2. Debt Reduction
    if cff < 0 and debt_change < 0:
        return "Debt Reduction", 90

    # 3. Shareholder Returns
    if payout >= 25 and cff < 0:
        return "Shareholder Returns", 85

    # 4. Growth Investing
    if investing < 0 and investment_intensity >= 8:
        return "Growth Investing", 85

    # 5. Acquisition / Investment Focus
    if (
        investing < 0
        and investment_growth >= 10
        and asset_growth < 8
    ):
        return "Acquisition / Investment Focus", 80

    # 6. Asset Expansion
    if asset_growth >= 10 or (
        cwip > previous_cwip and cwip > 0
    ):
        return "Asset Expansion", 85

    # 7. Cash Conservation
    if (
        cfo > 0
        and investment_intensity < 3
        and payout < 10
        and debt_change <= 0
    ):
        return "Cash Conservation", 80

    # 8. Balanced Allocation
    return "Balanced Allocation", 65


# ---------------------------------------------------------
# YEAR-WISE ANALYSIS
# ---------------------------------------------------------

def build_annual_analysis(bs, cf, pnl):

    annual = bs.merge(
        cf,
        on=KEYS,
        how="outer",
        validate="one_to_one"
    )

    annual = annual.merge(
        pnl,
        on=KEYS,
        how="outer",
        validate="one_to_one"
    )

    annual = annual.sort_values(
        ["company_id", "year"]
    ).reset_index(drop=True)

    annual = annual.replace(
        [np.inf, -np.inf],
        np.nan
    )

    grouped = annual.groupby(
        "company_id",
        sort=False
    )

    annual["previous_borrowings"] = grouped["borrowings"].shift(1)
    annual["previous_fixed_assets"] = grouped["fixed_assets"].shift(1)
    annual["previous_cwip"] = grouped["cwip"].shift(1)
    annual["previous_investments"] = grouped["investments"].shift(1)

    results = []

    for _, row in annual.iterrows():

        pattern, confidence = classify_pattern(row)

        results.append({
            "company_id": row["company_id"],
            "year": int(row["year"]),
            "capital_allocation": pattern,
            "confidence_score": confidence,
            "operating_cash_flow": row.get("operating_activity"),
            "investing_cash_flow": row.get("investing_activity"),
            "financing_cash_flow": row.get("financing_activity"),
            "borrowings": row.get("borrowings"),
            "fixed_assets": row.get("fixed_assets"),
            "cwip": row.get("cwip"),
            "investments": row.get("investments"),
            "sales": row.get("sales"),
            "dividend_payout_pct": row.get("dividend_payout"),
        })

    return pd.DataFrame(results)


# ---------------------------------------------------------
# PATTERN CHANGES
# ---------------------------------------------------------

def find_pattern_changes(annual_patterns):

    changes = []

    for company_id, group in annual_patterns.groupby("company_id"):

        group = group.sort_values(
            "year"
        ).reset_index(drop=True)

        for i in range(1, len(group)):

            previous = group.iloc[i - 1]
            current = group.iloc[i]

            if previous["capital_allocation"] != current["capital_allocation"]:

                changes.append({
                    "company_id": company_id,
                    "previous_year": previous["year"],
                    "current_year": current["year"],
                    "previous_pattern": previous["capital_allocation"],
                    "new_pattern": current["capital_allocation"],
                    "new_confidence_score": current["confidence_score"],
                })

    return pd.DataFrame(
        changes,
        columns=[
            "company_id",
            "previous_year",
            "current_year",
            "previous_pattern",
            "new_pattern",
            "new_confidence_score",
        ]
    )


# ---------------------------------------------------------
# UPDATE EXISTING CASH FLOW EXCEL
# ---------------------------------------------------------

def update_intelligence_excel(latest_summary):

    wb = load_workbook(INTELLIGENCE_FILE)

    ws = wb["Cash Flow Intelligence"]

    headers = {
        ws.cell(row=1, column=col).value: col
        for col in range(1, ws.max_column + 1)
    }

    new_columns = [
        "capital_allocation",
        "capital_allocation_confidence",
        "capital_allocation_year",
    ]

    for name in new_columns:

        if name not in headers:
            new_col = ws.max_column + 1
            ws.cell(row=1, column=new_col, value=name)
            headers[name] = new_col

    company_col = headers["company_id"]

    summary_lookup = (
        latest_summary
        .set_index("company_id")
        .to_dict("index")
    )

    for row_num in range(2, ws.max_row + 1):

        company_id = ws.cell(
            row=row_num,
            column=company_col
        ).value

        info = summary_lookup.get(company_id)

        if info is None:
            continue

        ws.cell(
            row=row_num,
            column=headers["capital_allocation"],
            value=info["capital_allocation"]
        )

        ws.cell(
            row=row_num,
            column=headers["capital_allocation_confidence"],
            value=info["confidence_score"]
        )

        ws.cell(
            row=row_num,
            column=headers["capital_allocation_year"],
            value=info["year"]
        )

    wb.save(INTELLIGENCE_FILE)


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():

    print("Starting Capital Allocation Intelligence...")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    if not INTELLIGENCE_FILE.exists():
        raise FileNotFoundError(INTELLIGENCE_FILE)

    conn = sqlite3.connect(DB_PATH)

    try:

        bs, bs_audit = load_and_clean_table(
            conn,
            "balancesheet",
            [
                "borrowings",
                "fixed_assets",
                "cwip",
                "investments",
                "total_assets",
            ]
        )

        cf, cf_audit = load_and_clean_table(
            conn,
            "cashflow",
            [
                "operating_activity",
                "investing_activity",
                "financing_activity",
                "net_cash_flow",
            ]
        )

        pnl, pnl_audit = load_and_clean_table(
            conn,
            "profitandloss",
            [
                "sales",
                "net_profit",
                "dividend_payout",
            ]
        )

    finally:
        conn.close()

    audit = pd.DataFrame(
        bs_audit + cf_audit + pnl_audit,
        columns=[
            "table_name",
            "company_id",
            "year",
            "duplicate_rows",
            "status",
        ]
    )

    audit.to_csv(
        AUDIT_FILE,
        index=False
    )

    print("Clean balance sheet records:", len(bs))
    print("Clean cash flow records:", len(cf))
    print("Clean profit and loss records:", len(pnl))
    print("Duplicate audit records:", len(audit))

    annual_patterns = build_annual_analysis(
        bs,
        cf,
        pnl
    )

    if annual_patterns.empty:
        raise RuntimeError(
            "No annual financial records available."
        )

    annual_patterns = annual_patterns.sort_values(
        ["company_id", "year"]
    )

    # Latest available annual pattern for each company
    latest_summary = (
        annual_patterns
        .groupby("company_id", as_index=False)
        .tail(1)
        .copy()
    )

    # Preserve the 92-company directory from existing workbook
    base = pd.read_excel(
        INTELLIGENCE_FILE,
        sheet_name="Cash Flow Intelligence"
    )

    base["company_id"] = base["company_id"].astype(str)

    latest_summary["company_id"] = (
        latest_summary["company_id"].astype(str)
    )

    latest_summary = base[
        ["company_id", "company_name"]
    ].merge(
        latest_summary,
        on="company_id",
        how="left",
        validate="one_to_one"
    )

    missing = latest_summary["capital_allocation"].isna()

    latest_summary.loc[
        missing,
        "capital_allocation"
    ] = "Insufficient Data"

    latest_summary.loc[
        missing,
        "confidence_score"
    ] = 0

    latest_summary.loc[
        missing,
        "year"
    ] = np.nan

    if len(latest_summary) != 92:
        raise RuntimeError(
            f"Expected 92 companies, found {len(latest_summary)}"
        )

    changes = find_pattern_changes(
        annual_patterns
    )

    distribution = (
        latest_summary["capital_allocation"]
        .value_counts()
        .rename_axis("capital_allocation")
        .reset_index(name="company_count")
    )

    # Save detailed workbook
    with pd.ExcelWriter(
        DETAIL_FILE,
        engine="openpyxl"
    ) as writer:

        annual_patterns.to_excel(
            writer,
            sheet_name="Annual Patterns",
            index=False
        )

        latest_summary.to_excel(
            writer,
            sheet_name="Latest Summary",
            index=False
        )

        distribution.to_excel(
            writer,
            sheet_name="Pattern Distribution",
            index=False
        )

        audit.to_excel(
            writer,
            sheet_name="Data Quality Audit",
            index=False
        )

    changes.to_csv(
        CHANGES_FILE,
        index=False
    )

    update_intelligence_excel(
        latest_summary
    )

    print("\nCAPITAL ALLOCATION COMPLETED")
    print("Companies:", len(latest_summary))
    print("Annual company-year records:", len(annual_patterns))
    print("Pattern changes:", len(changes))
    print("Companies with insufficient data:", int(missing.sum()))

    print("\nLATEST PATTERN DISTRIBUTION:")
    print(distribution.to_string(index=False))

    print("\nGENERATED FILES:")
    print("output\\capital_allocation_analysis.xlsx")
    print("output\\pattern_changes.csv")
    print("output\\capital_allocation_data_quality_audit.csv")
    print("Updated output\\cashflow_intelligence.xlsx")

    print("\nAll 92 company records checked.")


if __name__ == "__main__":
    main()
