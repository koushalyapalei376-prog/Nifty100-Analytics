from pathlib import Path
import pandas as pd

from src.etl.normaliser import normalize_ticker, normalize_period


RAW_DIR = Path("data/raw")

HEADER_ROW_1_FILES = {
    "analysis.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "companies.xlsx",
    "documents.xlsx",
    "profitandloss.xlsx",
    "prosandcons.xlsx",
}


def load_excel(filename):
    """Load one Excel workbook and return a cleaned DataFrame."""

    file_path = RAW_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    header = 1 if filename in HEADER_ROW_1_FILES else 0

    df = pd.read_excel(file_path, header=header)

    # Remove completely empty rows and columns
    df = df.dropna(how="all").dropna(axis=1, how="all")

    # Standardize column names
    df.columns = [str(col).strip().lower() for col in df.columns]

    # Standardize company ticker symbols
    if "company_id" in df.columns:
        df["company_id"] = df["company_id"].apply(
            lambda value: normalize_ticker(value) if pd.notna(value) else None
        )

    # Standardize company ID in companies workbook
    if filename == "companies.xlsx" and "id" in df.columns:
        df["id"] = df["id"].apply(
            lambda value: normalize_ticker(value) if pd.notna(value) else None
        )

    # Standardize financial year values
    if "year" in df.columns:
        df["year"] = df["year"].apply(
            lambda value: normalize_period(value) if pd.notna(value) else None
        )

    return df
