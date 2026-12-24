import pandas as pd
from pathlib import Path

title_row_files = [
    "analysis.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "companies.xlsx",
    "documents.xlsx",
    "profitandloss.xlsx",
    "prosandcons.xlsx"
]

for file in sorted(Path("data/raw").glob("*.xlsx")):
    header = 1 if file.name in title_row_files else 0
    df = pd.read_excel(file, header=header)

    print(f"\n{file.name}")
    print("Rows:", len(df))
    print("Columns:", len(df.columns))
    print("Column names:", list(df.columns))
