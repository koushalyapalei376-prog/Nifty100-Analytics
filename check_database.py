import sqlite3

connection = sqlite3.connect("db/nifty100.db")

tables = connection.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
).fetchall()

print("DATABASE TABLES AND COLUMNS")

for table in tables:
    table_name = table[0]

    print("\nTable:", table_name)

    columns = connection.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    print("Columns:", [column[1] for column in columns])

connection.close()