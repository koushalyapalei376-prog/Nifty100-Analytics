
from pathlib import Path
import sqlite3

import pandas as pd
import streamlit as st


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"


# ============================================================
# COMMON DATABASE QUERY FUNCTION
# ============================================================

def run_query(query, params=()):
    """
    Execute a SQL query and return the result as a DataFrame.
    """

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    connection = sqlite3.connect(DB_PATH)

    try:
        dataframe = pd.read_sql_query(
            query,
            connection,
            params=params
        )

        # Ensure column names are unique
        dataframe.columns = make_unique_columns(
            dataframe.columns
        )

        return dataframe

    finally:
        connection.close()


def make_unique_columns(columns):
    """
    Make duplicate DataFrame column names unique.
    """

    result = []
    counts = {}

    for column in columns:
        name = str(column)

        if name not in counts:
            counts[name] = 0
            result.append(name)
        else:
            counts[name] += 1
            result.append(f"{name}_{counts[name]}")

    return result


# ============================================================
# 1. COMPANY DIRECTORY
# ============================================================

@st.cache_data(ttl=600)
def get_companies():

    query = """
        SELECT
            c.id AS company_id,
            c.company_name,
            c.about_company,
            c.website,
            c.nse_profile,
            c.bse_profile,
            c.roce_percentage,
            c.roe_percentage,
            s.broad_sector,
            s.sub_sector,
            s.market_cap_category

        FROM companies c

        LEFT JOIN sectors s
            ON c.id = s.company_id

        ORDER BY c.company_name
    """

    return run_query(query)


# ============================================================
# 2. FINANCIAL RATIOS
# ============================================================

@st.cache_data(ttl=600)
def get_ratios(ticker, year=None):

    query = """
        SELECT
            r.company_id,
            r.year,
            r.net_profit_margin_pct,
            r.operating_profit_margin_pct,
            r.return_on_equity_pct,
            r.debt_to_equity,
            r.interest_coverage,
            r.asset_turnover,
            r.free_cash_flow_cr,
            r.capex_cr,
            r.earnings_per_share,
            r.book_value_per_share,
            r.dividend_payout_ratio_pct,
            r.total_debt_cr,
            r.cash_from_operations_cr,
            m.market_cap_crore,
            m.enterprise_value_crore,
            m.pe_ratio,
            m.pb_ratio,
            m.ev_ebitda,
            m.dividend_yield_pct

        FROM financial_ratios r

        LEFT JOIN market_cap m
            ON r.company_id = m.company_id
            AND r.year = m.year

        WHERE r.company_id = ?
    """

    params = [ticker]

    if year is not None:
        query += " AND r.year = ?"
        params.append(year)

    query += " ORDER BY r.year DESC"

    return run_query(query, tuple(params))


# ============================================================
# 3. PROFIT AND LOSS
# ============================================================

@st.cache_data(ttl=600)
def get_pl(ticker):

    query = """
        SELECT
            id,
            company_id,
            year,
            sales,
            expenses,
            operating_profit,
            opm_percentage,
            other_income,
            interest,
            depreciation,
            profit_before_tax,
            tax_percentage,
            net_profit,
            eps,
            dividend_payout

        FROM profitandloss

        WHERE company_id = ?

        ORDER BY year DESC
    """

    return run_query(query, (ticker,))


# ============================================================
# 4. BALANCE SHEET
# ============================================================

@st.cache_data(ttl=600)
def get_bs(ticker):

    query = """
        SELECT
            id,
            company_id,
            year,
            equity_capital,
            reserves,
            borrowings,
            other_liabilities,
            total_liabilities,
            fixed_assets,
            cwip,
            investments,
            other_asset,
            total_assets

        FROM balancesheet

        WHERE company_id = ?

        ORDER BY year DESC
    """

    return run_query(query, (ticker,))


# ============================================================
# 5. CASH FLOW
# ============================================================

@st.cache_data(ttl=600)
def get_cf(ticker):

    query = """
        SELECT
            id,
            company_id,
            year,
            operating_activity,
            investing_activity,
            financing_activity,
            net_cash_flow

        FROM cashflow

        WHERE company_id = ?

        ORDER BY year DESC
    """

    return run_query(query, (ticker,))


# ============================================================
# 6. SECTOR ANALYSIS
# ============================================================

@st.cache_data(ttl=600)
def get_sectors():

    query = """
        SELECT
            s.id,
            s.company_id,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            s.index_weight_pct,
            s.market_cap_category

        FROM sectors s

        LEFT JOIN companies c
            ON s.company_id = c.id

        ORDER BY s.broad_sector, c.company_name
    """

    return run_query(query)


# ============================================================
# 7. PEER COMPARISON
# ============================================================

@st.cache_data(ttl=600)
def get_peers(group_name):

    query = """
        WITH latest_ratios AS (
            SELECT
                company_id,
                year,
                net_profit_margin_pct,
                operating_profit_margin_pct,
                return_on_equity_pct,
                debt_to_equity,
                interest_coverage,
                asset_turnover,
                free_cash_flow_cr,
                capex_cr,
                earnings_per_share,
                book_value_per_share,
                dividend_payout_ratio_pct,
                total_debt_cr,
                cash_from_operations_cr,

                ROW_NUMBER() OVER (
                    PARTITION BY company_id
                    ORDER BY year DESC
                ) AS row_num

            FROM financial_ratios
        )

        SELECT
            p.peer_group_name,
            p.is_benchmark,
            c.id AS company_id,
            c.company_name,
            r.year,
            r.net_profit_margin_pct,
            r.operating_profit_margin_pct,
            r.return_on_equity_pct,
            r.debt_to_equity,
            r.interest_coverage,
            r.asset_turnover,
            r.free_cash_flow_cr,
            r.capex_cr,
            r.earnings_per_share,
            r.book_value_per_share,
            r.dividend_payout_ratio_pct,
            r.total_debt_cr,
            r.cash_from_operations_cr

        FROM peer_groups p

        LEFT JOIN companies c
            ON p.company_id = c.id

        LEFT JOIN latest_ratios r
            ON p.company_id = r.company_id
            AND r.row_num = 1

        WHERE p.peer_group_name = ?

        ORDER BY
            p.is_benchmark DESC,
            c.company_name
    """

    return run_query(query, (group_name,))


# ============================================================
# 8. VALUATION ANALYSIS
# ============================================================

@st.cache_data(ttl=600)
def get_valuation(ticker):

    query = """
        SELECT
            c.id AS company_id,
            c.company_name,
            s.broad_sector,
            m.year,
            m.pe_ratio,
            m.pb_ratio,
            m.ev_ebitda,
            m.market_cap_crore,
            r.free_cash_flow_cr,

            CASE
                WHEN m.market_cap_crore > 0
                THEN
                    r.free_cash_flow_cr * 100.0
                    / m.market_cap_crore
                ELSE NULL
            END AS fcf_yield_pct

        FROM companies c

        LEFT JOIN sectors s
            ON c.id = s.company_id

        LEFT JOIN market_cap m
            ON c.id = m.company_id

        LEFT JOIN financial_ratios r
            ON m.company_id = r.company_id
            AND m.year = r.year

        WHERE c.id = ?

        ORDER BY m.year DESC
    """

    return run_query(query, (ticker,))


# ============================================================
# 9. DATABASE INFORMATION
# ============================================================

def get_database_info():

    query = """
        SELECT
            name AS table_name

        FROM sqlite_master

        WHERE type = 'table'

        ORDER BY name
    """

    return run_query(query)
