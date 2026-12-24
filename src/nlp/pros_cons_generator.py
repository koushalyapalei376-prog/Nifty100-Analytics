
import sqlite3
from pathlib import Path

import pandas as pd


DB_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output")
OUTPUT_FILE = OUTPUT_DIR / "pros_cons_generated.csv"

MIN_CONFIDENCE = 60


def load_table(connection, table):
    df = pd.read_sql_query(f"SELECT * FROM {table}", connection)

    if "year" in df.columns:
        df["year"] = pd.to_numeric(df["year"], errors="coerce")

    numeric_columns = [
        column for column in df.columns
        if column not in ["id", "company_id", "year"]
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    if "year" in df.columns:
        df = df.dropna(subset=["year"])
        df = df.sort_values(["company_id", "year", "id"])
        df = df.drop_duplicates(
            subset=["company_id", "year"], keep="last"
        )

    return df


def latest_records(df):
    if df.empty:
        return {}

    df = df.sort_values(["year", "id"])
    return {
        row["company_id"]: row
        for _, row in df.groupby("company_id").tail(1).iterrows()
    }


def calculate_cagr(df, company_id, column):
    rows = df[df["company_id"] == company_id].dropna(
        subset=[column, "year"]
    ).sort_values("year")

    rows = rows[rows[column] > 0]

    if len(rows) < 2:
        return None

    first = rows.iloc[0]
    last = rows.iloc[-1]

    years = last["year"] - first["year"]

    if years <= 0:
        return None

    return ((last[column] / first[column]) ** (1 / years) - 1) * 100


def generate_insights(company_id, ratios, pnl, balance, market):
    insights = []

    r = ratios.get(company_id)
    p = pnl.get(company_id)
    b = balance.get(company_id)
    m = market.get(company_id)

    def add(kind, rule, message, confidence, source):
        if confidence > MIN_CONFIDENCE:
            insights.append({
                "company_id": company_id,
                "insight_type": kind,
                "insight": message,
                "confidence_score": confidence,
                "rule_id": rule,
                "source_metrics": source
            })

    # Latest financial indicators
    roe = r.get("return_on_equity_pct") if r is not None else None
    de = r.get("debt_to_equity") if r is not None else None
    icr = r.get("interest_coverage") if r is not None else None
    fcf = r.get("free_cash_flow_cr") if r is not None else None
    cfo = r.get("cash_from_operations_cr") if r is not None else None
    npm = r.get("net_profit_margin_pct") if r is not None else None
    opm = r.get("operating_profit_margin_pct") if r is not None else None
    dividend = r.get("dividend_payout_ratio_pct") if r is not None else None

    pe = m.get("pe_ratio") if m is not None else None
    pb = m.get("pb_ratio") if m is not None else None
    dividend_yield = m.get("dividend_yield_pct") if m is not None else None

    net_profit = p.get("net_profit") if p is not None else None
    sales = p.get("sales") if p is not None else None

    # Calculate growth using historical P&L records
    sales_growth = calculate_cagr(pnl_df, company_id, "sales")
    profit_growth = calculate_cagr(pnl_df, company_id, "net_profit")

    # CFO / PAT ratio
    cfo_pat = None
    if cfo is not None and net_profit is not None and net_profit > 0:
        cfo_pat = cfo / net_profit

    # Borrowing trend
    borrowing_growth = None
    borrowing_rows = balance_df[
        balance_df["company_id"] == company_id
    ].dropna(subset=["borrowings", "year"]).sort_values("year")

    if len(borrowing_rows) >= 2:
        first = borrowing_rows.iloc[0]["borrowings"]
        last = borrowing_rows.iloc[-1]["borrowings"]

        if first > 0:
            borrowing_growth = ((last / first) - 1) * 100

    # -------------------------------------------------
    # 12 PRO RULES
    # -------------------------------------------------

    if roe is not None and roe >= 20:
        add("pro", "PRO01", "Strong return on equity of {:.2f}%.".format(roe),
            90, "ROE")

    if roe is not None and 15 <= roe < 20:
        add("pro", "PRO02", "Healthy return on equity of {:.2f}%.".format(roe),
            85, "ROE")

    if de is not None and 0 <= de < 0.5:
        add("pro", "PRO03", "Low debt-to-equity ratio indicates moderate leverage.",
            88, "Debt-to-equity")

    if icr is not None and icr > 3:
        add("pro", "PRO04", "Strong interest coverage of {:.2f} times.".format(icr),
            88, "Interest coverage")

    if fcf is not None and fcf > 0:
        add("pro", "PRO05", "Company reports positive free cash flow.",
            85, "Free cash flow")

    if cfo_pat is not None and cfo_pat > 1:
        add("pro", "PRO06", "Operating cash flow exceeds reported net profit.",
            90, "CFO/PAT")

    if npm is not None and npm >= 15:
        add("pro", "PRO07", "Strong net profit margin of {:.2f}%.".format(npm),
            85, "Net profit margin")

    if opm is not None and opm >= 15:
        add("pro", "PRO08", "Strong operating profit margin of {:.2f}%.".format(opm),
            85, "Operating profit margin")

    if sales_growth is not None and sales_growth > 10:
        add("pro", "PRO09", "Sales CAGR of {:.2f}% indicates growth.".format(sales_growth),
            88, "Historical sales CAGR")

    if profit_growth is not None and profit_growth > 10:
        add("pro", "PRO10", "Net profit CAGR of {:.2f}% indicates growth.".format(profit_growth),
            88, "Historical profit CAGR")

    if pe is not None and 0 < pe < 20:
        add("pro", "PRO11", "P/E ratio is below 20 times.",
            75, "P/E ratio")

    if dividend_yield is not None and dividend_yield >= 2.5:
        add("pro", "PRO12", "Dividend yield of {:.2f}% indicates dividend income.".format(dividend_yield),
            80, "Dividend yield")

    # -------------------------------------------------
    # 12 CON RULES
    # -------------------------------------------------

    if roe is not None and roe < 8:
        add("con", "CON01", "Low return on equity of {:.2f}%.".format(roe),
            85, "ROE")

    if de is not None and de > 2:
        add("con", "CON02", "High debt-to-equity ratio indicates elevated leverage.",
            90, "Debt-to-equity")

    if icr is not None and icr < 1.5:
        add("con", "CON03", "Low interest coverage may indicate difficulty servicing interest.",
            90, "Interest coverage")

    if fcf is not None and fcf < 0:
        add("con", "CON04", "Negative free cash flow reported.",
            88, "Free cash flow")

    if cfo_pat is not None and cfo_pat < 0.5:
        add("con", "CON05", "Operating cash flow is weak relative to net profit.",
            88, "CFO/PAT")

    if npm is not None and npm < 0:
        add("con", "CON06", "Negative net profit margin reported.",
            95, "Net profit margin")

    if opm is not None and opm < 5:
        add("con", "CON07", "Low operating profit margin of {:.2f}%.".format(opm),
            82, "Operating profit margin")

    if sales_growth is not None and sales_growth < 0:
        add("con", "CON08", "Historical sales CAGR is negative.",
            85, "Historical sales CAGR")

    if profit_growth is not None and profit_growth < 0:
        add("con", "CON09", "Historical net profit CAGR is negative.",
            85, "Historical profit CAGR")

    if pe is not None and pe > 50:
        add("con", "CON10", "High P/E ratio may indicate expensive valuation.",
            82, "P/E ratio")

    if pb is not None and pb > 8:
        add("con", "CON11", "High price-to-book ratio may indicate expensive valuation.",
            82, "P/B ratio")

    if borrowing_growth is not None and borrowing_growth > 30:
        add("con", "CON12", "Borrowings increased by more than 30% over the available period.",
            85, "Historical borrowings")

    # -------------------------------------------------
    # FALLBACKS: transparently identify rule limitations
    # -------------------------------------------------

    if not any(x["insight_type"] == "pro" for x in insights):
        add(
            "pro", "PRO_FALLBACK",
            "No predefined positive threshold was triggered; review the available financial indicators.",
            61, "Rule-based screening limitation"
        )

    if not any(x["insight_type"] == "con" for x in insights):
        add(
            "con", "CON_FALLBACK",
            "No predefined risk threshold was triggered; risks outside this rule-based screen remain unassessed.",
            61, "Rule-based screening limitation"
        )

    return insights


# -------------------------------------------------
# MAIN PROGRAM
# -------------------------------------------------

print("Starting Pros & Cons Generator...")

if not DB_PATH.exists():
    raise FileNotFoundError(f"Database not found: {DB_PATH}")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with sqlite3.connect(DB_PATH) as connection:
    companies_df = pd.read_sql_query(
        "SELECT id AS company_id, company_name FROM companies",
        connection
    )

    ratios_df = load_table(connection, "financial_ratios")
    pnl_df = load_table(connection, "profitandloss")
    balance_df = load_table(connection, "balancesheet")
    market_df = load_table(connection, "market_cap")

ratios = latest_records(ratios_df)
pnl = latest_records(pnl_df)
balance = latest_records(balance_df)
market = latest_records(market_df)

all_insights = []

for company_id in companies_df["company_id"]:
    company_insights = generate_insights(
        company_id, ratios, pnl, balance, market
    )
    all_insights.extend(company_insights)

result = pd.DataFrame(all_insights)

if result.empty:
    raise RuntimeError("No insights were generated.")

result = result.sort_values(
    ["company_id", "insight_type", "confidence_score"],
    ascending=[True, True, False]
)

result.to_csv(OUTPUT_FILE, index=False)

# -------------------------------------------------
# VALIDATION
# -------------------------------------------------

pro_counts = result[result["insight_type"] == "pro"].groupby(
    "company_id"
).size()

con_counts = result[result["insight_type"] == "con"].groupby(
    "company_id"
).size()

missing_pros = set(companies_df["company_id"]) - set(pro_counts.index)
missing_cons = set(companies_df["company_id"]) - set(con_counts.index)

print("\nGENERATION COMPLETED")
print("Companies:", len(companies_df))
print("Total insights:", len(result))
print("Pro insights:", (result["insight_type"] == "pro").sum())
print("Con insights:", (result["insight_type"] == "con").sum())
print("Companies missing pros:", len(missing_pros))
print("Companies missing cons:", len(missing_cons))
print("Minimum confidence:", result["confidence_score"].min())
print("Output:", OUTPUT_FILE)

if missing_pros or missing_cons:
    raise RuntimeError("Company coverage validation failed.")

if (result["confidence_score"] <= MIN_CONFIDENCE).any():
    raise RuntimeError("Confidence threshold validation failed.")

print("\nAll coverage and confidence checks passed.")
