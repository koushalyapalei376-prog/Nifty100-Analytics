import pandas as pd

files = ["companies.xlsx", "profitandloss.xlsx", "balancesheet.xlsx"]

for filename in files:
    print("\n" + "=" * 60)
    print("FILE:", filename)

    df = pd.read_excel("data/raw/" + filename, header=None, nrows=5)

    for i, row in df.iterrows():
        print("Row", i, ":", row.dropna().tolist())
