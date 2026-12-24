
import re
import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
INPUT_FILE = BASE_DIR / "data" / "raw" / "analysis.xlsx"
DB_FILE = BASE_DIR / "db" / "nifty100.db"
OUTPUT_DIR = BASE_DIR / "output"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PATTERN = re.compile(
    r"(\d+)\s*Years?:?\s*(-?\d+(?:\.\d+)?)\s*%",
    re.IGNORECASE
)

METRIC_COLUMNS = [
    "compounded_sales_growth",
    "compounded_profit_growth",
    "stock_price_cagr",
    "roe",
]


def load_analysis():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    df = pd.read_excel(INPUT_FILE, header=1)

    required = ["company_id"] + METRIC_COLUMNS
    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    return df


def parse_analysis(df):
    parsed_rows = []
    failure_rows = []

    for _, row in df.iterrows():
        company_id = str(row["company_id"]).strip()

        for metric in METRIC_COLUMNS:
            raw_value = row[metric]

            if pd.isna(raw_value):
                failure_rows.append({
                    "company_id": company_id,
                    "metric_type": metric,
                    "raw_text": "",
                    "reason": "Empty value"
                })
                continue

            text = str(raw_value).strip()
            match = PATTERN.fullmatch(text)

            if match:
                parsed_rows.append({
                    "company_id": company_id,
                    "metric_type": metric,
                    "period_years": int(match.group(1)),
                    "value_pct": float(match.group(2))
                })
            else:
                failure_rows.append({
                    "company_id": company_id,
                    "metric_type": metric,
                    "raw_text": text,
                    "reason": "Does not match required Years percentage pattern"
                })

    parsed = pd.DataFrame(parsed_rows, columns=[
        "company_id", "metric_type", "period_years", "value_pct"
    ])

    failures = pd.DataFrame(failure_rows, columns=[
        "company_id", "metric_type", "raw_text", "reason"
    ])

    return parsed, failures


def calculate_cagr(start, end, years):
    if pd.isna(start) or pd.isna(end):
        return None

    if start <= 0 or end <= 0 or years <= 0:
        return None

    return ((end / start) ** (1 / years) - 1) * 100


def cross_validate(parsed):
    if not DB_FILE.exists():
        raise FileNotFoundError(DB_FILE)

    conn = sqlite3.connect(DB_FILE)

    try:
        pnl = pd.read_sql_query(
            """
            SELECT company_id, year, sales, net_profit
            FROM profitandloss
            ORDER BY company_id, year
            """,
            conn
        )
    finally:
        conn.close()

    # Database year values may be stored as text.
    pnl["year"] = pd.to_numeric(pnl["year"], errors="coerce")
    pnl = pnl.dropna(subset=["year"])
    pnl["year"] = pnl["year"].astype(int)

    review_rows = []

    for _, item in parsed.iterrows():
        if item["period_years"] != 5:
            continue

        metric = item["metric_type"]

        if metric not in [
            "compounded_sales_growth",
            "compounded_profit_growth"
        ]:
            continue

        column = (
            "sales"
            if metric == "compounded_sales_growth"
            else "net_profit"
        )

        company_data = pnl[
            pnl["company_id"] == item["company_id"]
        ].copy()

        company_data[column] = pd.to_numeric(
            company_data[column], errors="coerce"
        )

        company_data = company_data.dropna(
            subset=["year", column]
        ).sort_values("year")

        if company_data.empty:
            continue

        latest = company_data.iloc[-1]
        target_year = int(latest["year"]) - 5

        earlier = company_data[
            company_data["year"] <= target_year
        ]

        if earlier.empty:
            continue

        start = earlier.iloc[-1]
        years = int(latest["year"] - start["year"])

        computed = calculate_cagr(
            start[column],
            latest[column],
            years
        )

        if computed is None:
            continue

        divergence = abs(
            float(item["value_pct"]) - computed
        )

        if divergence > 5:
            review_rows.append({
                "company_id": item["company_id"],
                "metric_type": metric,
                "period_years": 5,
                "parsed_value_pct": item["value_pct"],
                "computed_cagr_pct": round(computed, 2),
                "divergence_pct_points": round(divergence, 2),
                "manual_review": True
            })

    return pd.DataFrame(review_rows, columns=[
        "company_id",
        "metric_type",
        "period_years",
        "parsed_value_pct",
        "computed_cagr_pct",
        "divergence_pct_points",
        "manual_review"
    ])


def main():
    print("Starting analysis parser...")

    df = load_analysis()
    parsed, failures = parse_analysis(df)

    parsed.to_csv(
        OUTPUT_DIR / "analysis_parsed.csv",
        index=False
    )

    failures.to_csv(
        OUTPUT_DIR / "parse_failures.csv",
        index=False
    )

    review = cross_validate(parsed)

    review.to_csv(
        OUTPUT_DIR / "cagr_manual_review.csv",
        index=False
    )

    print("\nPARSER COMPLETED")
    print("Input records:", len(df))
    print("Parsed values:", len(parsed))
    print("Parse failures:", len(failures))
    print("Manual review flags:", len(review))

    print("\nGenerated files:")
    print("output/analysis_parsed.csv")
    print("output/parse_failures.csv")
    print("output/cagr_manual_review.csv")


if __name__ == "__main__":
    main()
