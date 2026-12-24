import pandas as pd

files = [
    "companies.xlsx",
    "profitandloss.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "analysis.xlsx",
    "documents.xlsx",
    "prosandcons.xlsx"
]

for filename in files:
    path = "data/raw/" + filename
    print("\n" + "=" * 70)
    print("FILE:", filename)

    df = pd.read_excel(path, header=None, nrows=10)

    for index, row in df.iterrows():
        print(index, row.dropna().tolist())
