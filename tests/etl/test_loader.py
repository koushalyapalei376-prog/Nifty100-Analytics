import pytest
from pathlib import Path
from src.etl.loader import load_excel


def test_load_companies():
    df = load_excel("companies.xlsx")
    assert len(df) == 92
    assert "company_name" in df.columns
    assert "id" in df.columns


def test_load_profitandloss():
    df = load_excel("profitandloss.xlsx")
    assert len(df) == 1276
    assert "sales" in df.columns
    assert "net_profit" in df.columns


def test_load_balancesheet():
    df = load_excel("balancesheet.xlsx")
    assert len(df) == 1312
    assert "total_assets" in df.columns
    assert "borrowings" in df.columns


def test_load_cashflow():
    df = load_excel("cashflow.xlsx")
    assert len(df) == 1187
    assert "operating_activity" in df.columns


def test_load_stock_prices():
    df = load_excel("stock_prices.xlsx")
    assert len(df) == 5520
    assert "close_price" in df.columns


def test_load_financial_ratios():
    df = load_excel("financial_ratios.xlsx")
    assert len(df) == 1184
    assert "return_on_equity_pct" in df.columns


def test_load_all_12_files():
    files = list(Path("data/raw").glob("*.xlsx"))
    assert len(files) == 12

    for file in files:
        df = load_excel(file.name)
        assert len(df) > 0


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        load_excel("missing_file.xlsx")


def test_company_tickers_are_uppercase():
    df = load_excel("companies.xlsx")
    assert all(
        ticker == ticker.upper()
        for ticker in df["id"]
        if isinstance(ticker, str)
    )


def test_company_ids_are_not_missing():
    df = load_excel("companies.xlsx")
    assert df["id"].notna().all()