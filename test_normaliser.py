from src.etl.normaliser import normalize_year, normalize_ticker

print("Year tests:")
print("Mar-13 =", normalize_year("Mar-13"))
print("Dec 2012 =", normalize_year("Dec 2012"))
print("2024 =", normalize_year("2024"))

print("\nTicker tests:")
print(" tcs  =", normalize_ticker(" tcs "))
print("HDFCBANK =", normalize_ticker("HDFCBANK"))
