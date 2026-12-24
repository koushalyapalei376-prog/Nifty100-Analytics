
from pathlib import Path
import sqlite3

from src.etl.loader import load_excel


DB_PATH = Path("db/nifty100.db")

TABLES = [
    "analysis",
    "balancesheet",
    "cashflow",
    "companies",
    "documents",
    "financial_ratios",
    "market_cap",
    "peer_groups",
    "profitandloss",
    "prosandcons",
    "sectors",
    "stock_prices",
]


def create_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
        for table in TABLES:
            df = load_excel(f"{table}.xlsx")
            df.to_sql(table, connection, if_exists="replace", index=False)
            print(f"Loaded {table}: {len(df)} rows")

    print(f"\nDatabase created successfully: {DB_PATH.resolve()}")


if __name__ == "__main__":
    create_database()
