import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"
REPORT_DIR = ROOT / "reports"

FEATURES = [
    "return_on_equity_pct",
    "debt_to_equity",
    "revenue_cagr_5yr",
    "fcf_cagr_5yr",
    "operating_profit_margin_pct",
]


def calculate_cagr(start, end):
    """Calculate five-year CAGR only for positive endpoint values."""
    if pd.isna(start) or pd.isna(end):
        return np.nan
    if start <= 0 or end <= 0:
        return np.nan
    return ((end / start) ** (1 / 5) - 1) * 100


def load_features(con):
    companies = pd.read_sql_query(
        "SELECT id AS company_id FROM companies", con
    ).drop_duplicates("company_id")

    sectors = pd.read_sql_query(
        "SELECT company_id, broad_sector FROM sectors", con
    ).drop_duplicates("company_id")

    ratios = pd.read_sql_query(
        """
        SELECT company_id, year, return_on_equity_pct,
               debt_to_equity, free_cash_flow_cr,
               operating_profit_margin_pct
        FROM financial_ratios
        """,
        con,
    )

    ratios["year"] = pd.to_numeric(ratios["year"], errors="coerce")
    ratios = ratios[ratios["year"].between(2011, 2024)]

    numeric_ratio_cols = [
        "return_on_equity_pct",
        "debt_to_equity",
        "free_cash_flow_cr",
        "operating_profit_margin_pct",
    ]

    for col in numeric_ratio_cols:
        ratios[col] = pd.to_numeric(ratios[col], errors="coerce")

    # Resolve duplicate company-year rows without changing the database.
    ratios = (
        ratios.groupby(["company_id", "year"], as_index=False)[numeric_ratio_cols]
        .mean()
    )

    latest = (
        ratios.sort_values("year")
        .groupby("company_id")
        .tail(1)
        .copy()
    )

    latest = latest[
        [
            "company_id",
            "return_on_equity_pct",
            "debt_to_equity",
            "operating_profit_margin_pct",
        ]
    ]

    # Calculate revenue CAGR from P&L sales, excluding non-numeric TTM.
    pl = pd.read_sql_query(
        "SELECT company_id, year, sales FROM profitandloss", con
    )
    pl["year"] = pd.to_numeric(pl["year"], errors="coerce")
    pl["sales"] = pd.to_numeric(pl["sales"], errors="coerce")
    pl = pl[pl["year"].between(2011, 2024)]

    pl = (
        pl.groupby(["company_id", "year"], as_index=False)["sales"]
        .mean()
    )

    revenue_growth = {}
    for company_id, group in pl.groupby("company_id"):
        group = group.set_index("year")["sales"].sort_index()
        if group.empty:
            revenue_growth[company_id] = np.nan
            continue

        latest_year = int(group.index.max())
        start_year = latest_year - 5

        if start_year in group.index and latest_year in group.index:
            revenue_growth[company_id] = calculate_cagr(
                group.loc[start_year], group.loc[latest_year]
            )
        else:
            revenue_growth[company_id] = np.nan

    # Calculate FCF CAGR using the same five-year endpoint method.
    fcf_growth = {}
    for company_id, group in ratios.groupby("company_id"):
        group = group.set_index("year")["free_cash_flow_cr"].sort_index()
        if group.empty:
            fcf_growth[company_id] = np.nan
            continue

        latest_year = int(group.index.max())
        start_year = latest_year - 5

        if start_year in group.index and latest_year in group.index:
            fcf_growth[company_id] = calculate_cagr(
                group.loc[start_year], group.loc[latest_year]
            )
        else:
            fcf_growth[company_id] = np.nan

    data = companies.merge(latest, on="company_id", how="left")
    data = data.merge(sectors, on="company_id", how="left")

    data["revenue_cagr_5yr"] = data["company_id"].map(revenue_growth)
    data["fcf_cagr_5yr"] = data["company_id"].map(fcf_growth)

    data["broad_sector"] = data["broad_sector"].fillna("Unknown")

    return data


def impute_missing_features(data):
    """Use sector medians, then global medians as fallback."""
    for feature in FEATURES:
        data[feature] = pd.to_numeric(data[feature], errors="coerce")
        global_median = data[feature].median()

        if pd.isna(global_median):
            raise ValueError(
                f"Feature {feature} has no valid values anywhere."
            )

        sector_medians = data.groupby("broad_sector")[feature].transform(
            "median"
        )
        data[feature] = data[feature].fillna(sector_medians)
        data[feature] = data[feature].fillna(global_median)

    return data


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    with sqlite3.connect(DB_PATH) as con:
        data = load_features(con)

    if len(data) != 92:
        raise ValueError(
            f"Expected 92 master companies, found {len(data)}."
        )

    data = impute_missing_features(data)

    X = data[FEATURES].to_numpy(dtype=float)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Elbow analysis for k=2 through k=10.
    ks = range(2, 11)
    inertias = []

    for k in ks:
        model = KMeans(
            n_clusters=k,
            random_state=42,
            n_init=10,
        )
        model.fit(X_scaled)
        inertias.append(model.inertia_)

    plt.figure(figsize=(9, 5))
    plt.plot(list(ks), inertias, marker="o")
    plt.xticks(list(ks))
    plt.xlabel("Number of clusters (k)")
    plt.ylabel("Inertia")
    plt.title("KMeans Elbow Method - Nifty100 Companies")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    elbow_path = REPORT_DIR / "elbow_plot.png"
    plt.savefig(elbow_path, dpi=150)
    plt.close()

    # Final five-cluster model.
    kmeans = KMeans(
        n_clusters=5,
        random_state=42,
        n_init=10,
    )
    cluster_ids = kmeans.fit_predict(X_scaled)

    distances = np.linalg.norm(
        X_scaled - kmeans.cluster_centers_[cluster_ids],
        axis=1,
    )

    result = pd.DataFrame({
        "company_id": data["company_id"],
        "cluster_id": cluster_ids,
        # Provisional labels; refine after reviewing Day 37 profiles.
        "cluster_name": [f"Archetype {i + 1}" for i in cluster_ids],
        "distance_from_centroid": distances,
    })

    output_path = OUTPUT_DIR / "cluster_labels.csv"
    result.sort_values("company_id").to_csv(output_path, index=False)

    print("\n========== DAY 36 CLUSTERING RESULTS ==========")
    print("Master companies:", len(data))
    print("Features:", ", ".join(FEATURES))
    print("Clusters:", result["cluster_id"].nunique())
    print("\nCluster company counts:")
    print(result["cluster_id"].value_counts().sort_index().to_string())
    print("\nMissing values after imputation:")
    print(data[FEATURES].isna().sum().to_string())
    print("\nElbow plot:", elbow_path)
    print("Cluster labels:", output_path)
    print("\nPreview:")
    print(result.head(10).to_string(index=False))
    print("\nDay 36 clustering completed.")


if __name__ == "__main__":
    main()
