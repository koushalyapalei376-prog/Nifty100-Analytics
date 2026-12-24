import pytest
from src.etl.normaliser import normalize_year, normalize_ticker, normalize_period


@pytest.mark.parametrize("value, expected", [
    ("Mar-13", 2013),
    ("Mar-14", 2014),
    ("Dec 2012", 2012),
    ("2024", 2024),
    ("Jan 2020", 2020),
    ("Sep-25", 2025),
    ("Mar-68", 2068),
    ("Mar-69", 1969),
    ("2025-03-31", 2025),
    ("Dec-99", 1999),
])
def test_normalize_year(value, expected):
    assert normalize_year(value) == expected


@pytest.mark.parametrize("value, expected", [
    ("tcs", "TCS"),
    (" TCS ", "TCS"),
    ("HDFCBANK", "HDFCBANK"),
    ("abb", "ABB"),
    ("AdaniEnsol", "ADANIENSOL"),
])
def test_normalize_ticker(value, expected):
    assert normalize_ticker(value) == expected


@pytest.mark.parametrize("value, expected", [
    ("TTM", "TTM"),
    (" ttm ", "TTM"),
    ("Mar-13", 2013),
    ("Dec 2012", 2012),
])
def test_normalize_period(value, expected):
    assert normalize_period(value) == expected


@pytest.mark.parametrize("value", [None, "", "   "])
def test_invalid_ticker(value):
    with pytest.raises(ValueError):
        normalize_ticker(value)


@pytest.mark.parametrize("value", [None, "", "unknown"])
def test_invalid_year(value):
    with pytest.raises(ValueError):
        normalize_year(value)


def test_invalid_period():
    with pytest.raises(ValueError):
        normalize_period("unknown")
