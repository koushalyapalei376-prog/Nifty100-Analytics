from pathlib import Path
import pandas as pd

folder = Path("data/raw")

for file in sorted(folder.glob("*.xlsx")):
    print("\n" + "=" * 60)
    print("FILE:", file.name)

    try:
        excel = pd.ExcelFile(file)
        for sheet in excel.sheet_names:
            df = pd.read_excel(file, sheet_name=sheet, nrows=0)
            print("\nSHEET:", sheet)
            print("COLUMNS:", list(df.columns))
    except Exception as e:
        print("ERROR:", e)
