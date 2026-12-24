
from pathlib import Path
import sqlite3
import pandas as pd


DB_PATH = Path("db/nifty100.db")
OUTPUT_PATH = Path("output/validation_failures.csv")


def validate_database():
    """Run initial data quality checks on the Nifty100 database."""

    failures = []

    with sqlite3.connect(DB_PATH) as connection:

        tables = [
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

        # DQ-01: Primary key uniqueness
        for table in tables:
            query = f"""
                SELECT id, COUNT(*) AS occurrences
                FROM {table}
                GROUP BY id
                HAVING COUNT(*) > 1
            """
            for row in connection.execute(query):
                failures.append({
                    "rule": "DQ-01",
                    "table": table,
                    "record_id": row[0],
                    "issue": "Duplicate primary key",
                })

        # DQ-02: Company ID completeness
        for table in tables:
            columns = [
                row[1]
                for row in connection.execute(
                    f"PRAGMA table_info({table})"
                )
            ]

            if "company_id" in columns:
                query = f"""
                    SELECT id
                    FROM {table}
                    WHERE company_id IS NULL OR TRIM(company_id) = ''
                """
                for row in connection.execute(query):
                    failures.append({
                        "rule": "DQ-02",
                        "table": table,
                        "record_id": row[0],
                        "issue": "Missing company ID",
                    })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(
        failures,
        columns=["rule", "table", "record_id", "issue"]
    ).to_csv(OUTPUT_PATH, index=False)

    print("Data quality validation completed.")
    print("Failures found:", len(failures))
    print("Report saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    validate_database()

from pathlib import Path
import sqlite3
import pandas as pd


DB_PATH = Path("db/nifty100.db")
OUTPUT_PATH = Path("output/validation_failures.csv")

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

FINANCIAL_TABLES = [
    "balancesheet",
    "cashflow",
    "financial_ratios",
    "profitandloss",
]


def validate_database():
    failures = []

    with sqlite3.connect(DB_PATH) as connection:

        # DQ-01: Primary key uniqueness
        for table in TABLES:
            query = f"""
                SELECT id, COUNT(*)
                FROM {table}
                GROUP BY id
                HAVING COUNT(*) > 1
            """

            for record_id, count in connection.execute(query):
                failures.append({
                    "rule": "DQ-01",
                    "table": table,
                    "record_id": record_id,
                    "issue": f"Duplicate ID found {count} times",
                })

        # DQ-02: Company-year uniqueness
        for table in FINANCIAL_TABLES:
            query = f"""
                SELECT company_id, year, COUNT(*)
                FROM {table}
                WHERE company_id IS NOT NULL
                  AND year IS NOT NULL
                GROUP BY company_id, year
                HAVING COUNT(*) > 1
            """

            for company_id, year, count in connection.execute(query):
                failures.append({
                    "rule": "DQ-02",
                    "table": table,
                    "record_id": f"{company_id}-{year}",
                    "issue": f"Duplicate company-year records: {count}",
                })

        # DQ-03: Foreign-key / company reference integrity
        for table in TABLES:
            columns = [
                row[1]
                for row in connection.execute(
                    f"PRAGMA table_info({table})"
                )
            ]

            if "company_id" not in columns or table == "companies":
                continue

            query = f"""
                SELECT x.id, x.company_id
                FROM {table} x
                LEFT JOIN companies m ON x.company_id = m.id
                WHERE x.company_id IS NOT NULL
                  AND m.id IS NULL
            """

            for record_id, company_id in connection.execute(query):
                failures.append({
                    "rule": "DQ-03",
                    "table": table,
                    "record_id": record_id,
                    "issue": f"Unmatched company ID: {company_id}",
                })

        # DQ-04: Balance Sheet equation validation
        query = """
            SELECT id, company_id, year,
                   total_assets, total_liabilities
            FROM balancesheet
            WHERE total_assets IS NOT NULL
              AND total_assets != 0
              AND total_liabilities IS NOT NULL
              AND ABS(total_assets - total_liabilities)
                  * 100.0 / ABS(total_assets) >= 1
        """

        for record_id, company_id, year, assets, liabilities in connection.execute(query):
            failures.append({
                "rule": "DQ-04",
                "table": "balancesheet",
                "record_id": record_id,
                "issue": (
                    f"Balance difference exceeds 1%: "
                    f"{company_id}, {year}, assets={assets}, "
                    f"liabilities={liabilities}"
                ),
            })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(
        failures,
        columns=["rule", "table", "record_id", "issue"]
    ).to_csv(OUTPUT_PATH, index=False)

    print("Data quality validation completed.")
    print("Total failures:", len(failures))
    print("Report saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    validate_database()
