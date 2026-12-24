\# Nifty100 Analytics – Data Quality Report



\*\*Project:\*\* Nifty100 Analytics

\*\*Date:\*\* 16 December 2026

\*\*Total Datasets:\*\* 12

\*\*Total Records:\*\* 12,892

\*\*Total Companies:\*\* 92



\## 1. Data Loading Summary



All 12 source Excel files were successfully loaded into the SQLite database.



| Dataset | Records |

|---|---:|

| Analysis | 20 |

| Balance Sheet | 1,312 |

| Cashflow | 1,187 |

| Companies | 92 |

| Documents | 1,585 |

| Financial Ratios | 1,184 |

| Market Cap | 552 |

| Peer Groups | 56 |

| Profit \& Loss | 1,276 |

| Pros \& Cons | 16 |

| Sectors | 92 |

| Stock Prices | 5,520 |

| \*\*Total\*\* | \*\*12,892\*\* |



\## 2. Duplicate Investigation



| Dataset | Identical Groups | Conflicting Groups |

|---|---:|---:|

| Balance Sheet | 45 | 88 |

| Cashflow | 24 | 11 |

| Financial Ratios | 72 | 11 |

| Profit \& Loss | 13 | 0 |

| Other 8 datasets | 0 | 0 |



\## 3. Conflicting Records



\- Balance Sheet: 88 conflicting company-year groups.

\- Cashflow: 11 conflicting groups belonging to ABB (2014–2024).

\- Financial Ratios: 11 conflicting groups belonging to ABB (2014–2024).



Conflicting records are preserved for further verification. No financial values were deleted or arbitrarily selected.



\## 4. Missing Value Investigation



\- Documents: 52 missing annual report values.

\- Pros \& Cons: 5 missing Pros values and 1 missing Cons value.

\- Analysis: No missing values.

\- Companies: No missing company IDs.

\- Sectors: No missing company IDs.

\- Peer Groups: No missing values.



Records with missing optional information are retained and flagged for review.



\## 5. Cleaning Decisions



1\. Preserve original Excel source files.

2\. Preserve raw database records.

3\. Identify identical duplicate records for controlled deduplication in the cleaned dataset.

4\. Retain conflicting financial records until verified against reliable sources.

5\. Flag missing annual reports, Pros and Cons for review.

6\. Do not delete valid company or financial records.



\## 6. Conclusion



All 12 datasets were loaded successfully, containing 12,892 records for 92 companies.



Duplicate and missing-value investigations have been completed. Further data-quality validation and implementation of the required 16 data-quality rules are pending.



\*\*Status:\*\* Data loading and initial data-quality investigation completed.
