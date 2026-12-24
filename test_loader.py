from pathlib import Path
from src.etl.loader import load_excel

for file in sorted(Path("data/raw").glob("*.xlsx")):
    try:
        df = load_excel(file.name)
        print(f"{file.name}: {len(df)} rows, {len(df.columns)} columns - OK")
    except Exception as e:
        print(f"{file.name}: ERROR - {e}")
