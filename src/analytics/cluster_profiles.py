import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics.clustering import (
    FEATURES,
    load_features,
    impute_missing_features,
)

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"
REPORT_DIR = ROOT / "reports"

KPI_COLUMNS = [
    "net_profit_margin_pct",
    "operating_profit_margin_pct",
    "return_on_equity_pct",
    "debt_to_equity",
    "interest_coverage",
    "asset_turnover",
    "free_cash_flow_cr",
    "capex_cr",
    "earnings_per_share",
    "dividend_payout_ratio_pct",
]

KPI_LABELS = {
    "net_profit_margin_pct": "Net Profit Margin (%)",
    "operating_profit_margin_pct": "Operating Profit Margin (%)",
    "return_on_equity_pct": "Return on Equity (%)",
    "debt_to_equity": "Debt to Equity",
    "interest_coverage": "Interest Coverage",
    "asset_turnover": "Asset Turnover",
    "free_cash_flow_cr": "Free Cash Flow (Cr)",
    "capex_cr": "Capital Expenditure (Cr)",
    "earnings_per_share": "Earnings per Share",
    "dividend_payout_ratio_pct": "Dividend Payout Ratio (%)",
}

FEATURE_LABELS = {
    "return_on_equity_pct": "ROE",
    "debt_to_equity": "Debt/Equity",
    "revenue_cagr_5yr": "Revenue Growth",
    "fcf_cagr_5yr": "FCF Growth",
    "operating_profit_margin_pct": "Operating Margin",
}


def load_cluster_labels():
    path = OUTPUT_DIR / "cluster_labels.csv"
    if not path.exists():
        raise FileNotFoundError("Run Day 36 clustering first.")

    labels = pd.read_csv(path)
    required = {"company_id", "cluster_id"}
    if not required.issubset(labels.columns):
        raise ValueError("Cluster labels CSV has an unexpected schema.")

    if labels["company_id"].nunique() != 92:
        raise ValueError("Expected 92 unique clustered companies.")

    return labels


def create_cluster_profiles():
    labels = load_cluster_labels()

    with sqlite3.connect(DB_PATH) as con:
        features = load_features(con)

    features = impute_missing_features(features)

    data = features.merge(
        labels[["company_id", "cluster_id"]],
        on="company_id",
        how="inner",
        validate="one_to_one",
    )

    # Calculate actual cluster means and medians.
    grouped = data.groupby("cluster_id")
    means = grouped[FEATURES].mean()
    medians = grouped[FEATURES].median()
    sizes = grouped.size()

    # Rank cluster medians against the full 92-company population.
    overall_median = data[FEATURES].median()
    overall_std = data[FEATURES].std().replace(0, np.nan)

    relative = (medians - overall_median) / overall_std

    # Lower debt/equity is generally a favourable direction.
    relative["debt_to_equity"] *= -1

    names = {}
    for cluster_id in medians.index:
        scores = relative.loc[cluster_id].dropna().sort_values(
            ascending=False
        )
        positive = scores[scores > 0]

        if len(positive) >= 2:
            first, second = positive.index[:2]
            name = (
                f"{FEATURE_LABELS[first]} & "
                f"{FEATURE_LABELS[second]} Leaders"
            )
        elif len(positive) == 1:
            first = positive.index[0]
            name = f"{FEATURE_LABELS[first]} Strength"
        else:
            name = "Lower Relative Fundamentals"

        names[cluster_id] = f"{name} (C{cluster_id})"

    profile = pd.DataFrame({
        "cluster_id": sizes.index,
        "cluster_name": [names[i] for i in sizes.index],
        "company_count": sizes.values,
    })

    for feature in FEATURES:
        profile[f"{feature}_mean"] = means[feature].values
        profile[f"{feature}_median"] = medians[feature].values

    profile.to_csv(
        OUTPUT_DIR / "cluster_profiles.csv",
        index=False,
    )

    # Update the cluster labels with the profile-based names.
    labels["cluster_name"] = labels["cluster_id"].map(names)
    labels.to_csv(
        OUTPUT_DIR / "cluster_labels.csv",
        index=False,
    )

    print("\n--- Cluster Profiles ---")
    print(profile.to_string(index=False))
    print("\nProfile-based cluster names:")
    for cluster_id, name in names.items():
        print(f"Cluster {cluster_id}: {name}")

    return data, profile


def load_latest_kpis():
    with sqlite3.connect(DB_PATH) as con:
        companies = pd.read_sql_query(
            "SELECT id AS company_id, company_name FROM companies",
            con,
        )

        ratios = pd.read_sql_query(
            """
            SELECT company_id, year,
                   net_profit_margin_pct,
                   operating_profit_margin_pct,
                   return_on_equity_pct,
                   debt_to_equity,
                   interest_coverage,
                   asset_turnover,
                   free_cash_flow_cr,
                   capex_cr,
                   earnings_per_share,
                   dividend_payout_ratio_pct
            FROM financial_ratios
            """,
            con,
        )

        sectors = pd.read_sql_query(
            "SELECT company_id, broad_sector FROM sectors",
            con,
        )

    ratios["year"] = pd.to_numeric(ratios["year"], errors="coerce")
    ratios = ratios[ratios["year"].between(2011, 2024)]

    for col in KPI_COLUMNS:
        ratios[col] = pd.to_numeric(ratios[col], errors="coerce")

    # Audit confirmed invalid placeholder without modifying source data.
    invalid_mask = ratios["dividend_payout_ratio_pct"] == -999

    invalid_records = ratios.loc[
        invalid_mask,
        ["company_id", "year", "dividend_payout_ratio_pct"]
    ].copy()

    invalid_records.to_csv(
        OUTPUT_DIR / "invalid_kpi_values.csv",
        index=False
    )

    # Convert only the confirmed -999 dividend placeholder to missing.
    ratios.loc[invalid_mask, "dividend_payout_ratio_pct"] = np.nan

    print("\nConfirmed invalid KPI placeholders:", len(invalid_records))

    # Audit duplicate company-year records before averaging.
    duplicate_audit = (
        ratios.groupby(["company_id", "year"])
        .size()
        .reset_index(name="record_count")
    )

    duplicate_audit = duplicate_audit[
        duplicate_audit["record_count"] > 1
    ]

    duplicate_audit.to_csv(
        OUTPUT_DIR / "duplicate_kpi_records.csv",
        index=False
    )

    print("Duplicate company-year groups:", len(duplicate_audit))

    # Average duplicate company-year rows for analysis only.
    ratios = (
        ratios.groupby(["company_id", "year"], as_index=False)[KPI_COLUMNS]
        .mean()
    )

    latest = (
        ratios.sort_values("year")
        .groupby("company_id")
        .tail(1)
        .copy()
    )

    # Report KPI coverage against all 92 master companies.
    coverage = companies.copy()

    latest_years = (
        ratios.groupby("company_id")["year"]
        .max()
        .rename("latest_ratio_year")
        .reset_index()
    )

    coverage = coverage.merge(
        latest_years,
        on="company_id",
        how="left"
    )

    coverage["has_latest_kpi_record"] = (
        coverage["latest_ratio_year"].notna()
    )

    coverage.to_csv(
        OUTPUT_DIR / "kpi_coverage_report.csv",
        index=False
    )

    missing_companies = coverage[
        ~coverage["has_latest_kpi_record"]
    ]

    print("\nMaster companies:", len(coverage))
    print("Companies with latest KPI records:", len(latest))
    print("Companies missing KPI records:", len(missing_companies))

    if not missing_companies.empty:
        print(
            missing_companies[
                ["company_id", "company_name"]
            ].to_string(index=False)
        )

    latest = latest.merge(
        companies,
        on="company_id",
        how="inner",
    )

    latest = latest.merge(
        sectors.drop_duplicates("company_id"),
        on="company_id",
        how="left",
    )

    latest["broad_sector"] = latest["broad_sector"].fillna("Unknown")

    return latest


def create_correlation_heatmap(kpis):
    correlation = kpis[KPI_COLUMNS].corr(method="pearson")

    fig, ax = plt.subplots(figsize=(13, 10))
    image = ax.imshow(
        correlation,
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
    )

    labels = [KPI_LABELS[col] for col in KPI_COLUMNS]
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=55, ha="right")
    ax.set_yticklabels(labels)

    for i in range(len(KPI_COLUMNS)):
        for j in range(len(KPI_COLUMNS)):
            value = correlation.iloc[i, j]
            if pd.notna(value):
                ax.text(
                    j, i, f"{value:.2f}",
                    ha="center",
                    va="center",
                    fontsize=7,
                )

    ax.set_title("Nifty100 - Pearson Correlation Heatmap (10 KPIs)")
    fig.colorbar(image, ax=ax, label="Pearson Correlation")
    fig.tight_layout()

    path = REPORT_DIR / "correlation_heatmap.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)

    print("\nCorrelation heatmap:", path)


def create_outlier_report(kpis):
    records = []

    # Calculate population Z-scores separately within each sector.
    for sector, group in kpis.groupby("broad_sector"):
        for metric in KPI_COLUMNS:
            values = group[metric].dropna()

            # Small sector samples produce unstable Z-scores.
            if len(values) < 5:
                continue

            mean = values.mean()
            std = values.std(ddof=0)

            if pd.isna(std) or std == 0:
                continue

            z_scores = (values - mean) / std
            outliers = group.loc[values.index].loc[z_scores.abs() > 3]

            for index, row in outliers.iterrows():
                records.append({
                    "company_id": row["company_id"],
                    "company_name": row["company_name"],
                    "broad_sector": sector,
                    "metric": metric,
                    "metric_value": row[metric],
                    "z_score": z_scores.loc[index],
                })

    columns = [
        "company_id",
        "company_name",
        "broad_sector",
        "metric",
        "metric_value",
        "z_score",
    ]

    report = pd.DataFrame(records, columns=columns)
    report.to_csv(OUTPUT_DIR / "outlier_report.csv", index=False)

    print("\nOutlier report rows:", len(report))
    print("Outlier report:", OUTPUT_DIR / "outlier_report.csv")

    if report.empty:
        print("No observations exceeded the absolute Z-score threshold of 3.")
    else:
        print(report.to_string(index=False))


def create_portfolio_stats(kpis):
    stats = []

    for metric in KPI_COLUMNS:
        values = kpis[metric].dropna()

        if values.empty:
            continue

        stats.append({
            "metric": metric,
            "sample_count": len(values),
            "P10": values.quantile(0.10),
            "P25": values.quantile(0.25),
            "P50": values.quantile(0.50),
            "P75": values.quantile(0.75),
            "P90": values.quantile(0.90),
            "Mean": values.mean(),
            "Std": values.std(),
        })

    result = pd.DataFrame(stats)
    result.to_csv(
        OUTPUT_DIR / "portfolio_stats.csv",
        index=False,
    )

    print("\nPortfolio Statistics:")
    print(result.to_string(index=False))
    print("\nPortfolio stats:", OUTPUT_DIR / "portfolio_stats.csv")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    print("========== SPRINT 6 DAY 37 ==========")

    create_cluster_profiles()

    kpis = load_latest_kpis()
    print("\nCompanies with latest KPI records:", len(kpis))

    create_correlation_heatmap(kpis)
    create_outlier_report(kpis)
    create_portfolio_stats(kpis)

    print("\n========== DAY 37 COMPLETED ==========")


if __name__ == "__main__":
    main()
