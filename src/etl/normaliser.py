import re
from datetime import date, datetime


def normalize_ticker(value):
    """Convert a company ticker into uppercase, trimmed text."""
    if value is None:
        raise ValueError("Ticker cannot be empty")

    ticker = str(value).strip().upper()

    if not ticker:
        raise ValueError("Ticker cannot be empty")

    return ticker


def normalize_year(value):
    """Extract a four-digit year from common financial year formats."""
    if value is None:
        raise ValueError("Year cannot be empty")

    if isinstance(value, (datetime, date)):
        return value.year

    text = str(value).strip()

    if not text:
        raise ValueError("Year cannot be empty")

    match = re.search(r"\b(19|20)\d{2}\b", text)

    if match:
        return int(match.group())

    match = re.fullmatch(r"[A-Za-z]{3}[- /](\d{2})", text)

    if match:
        short_year = int(match.group(1))
        return 2000 + short_year if short_year <= 68 else 1900 + short_year

    if text.isdigit() and len(text) == 2:
        short_year = int(text)
        return 2000 + short_year if short_year <= 68 else 1900 + short_year

    raise ValueError(f"Cannot normalize year: {value}")
def normalize_period(value):
    """Normalize a reporting period while preserving TTM."""
    if value is None:
        raise ValueError("Period cannot be empty")

    text = str(value).strip()

    if text.upper() == "TTM":
        return "TTM"

    return normalize_year(value)
