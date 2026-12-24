

\# Nifty100 Analytics – Duplicate Investigation Report



\*\*Date:\*\* 16 December 2026



\## 1. Summary



A duplicate company-year investigation was performed on four financial datasets.



\- Total records in database: 12,892

\- Duplicate company-year groups: 264

\- Identical groups: 154

\- Conflicting groups: 110



\## 2. Dataset-wise findings



| Dataset | Identical Groups | Conflicting Groups | Total |

|---|---:|---:|---:|

| Balance Sheet | 45 | 88 | 133 |

| Cashflow | 24 | 11 | 35 |

| Financial Ratios | 72 | 11 | 83 |

| Profit \& Loss | 13 | 0 | 13 |

| \*\*Total\*\* | \*\*154\*\* | \*\*110\*\* | \*\*264\*\* |



\## 3. Investigation findings



\### Identical records



154 groups contain identical financial values with different record IDs.



These records are candidates for deduplication in a separate analytics-cleaned dataset.



\### Conflicting records



110 groups contain different financial values for the same company and year.



The conflicting records require source verification before any selection or correction.



ABB has conflicting Cashflow and Financial Ratios records for 2014–2024.



Balance Sheet conflicts affect multiple companies, including ASIANPAINT, RELIANCE and TCS.



\## 4. Action Plan



1\. Preserve all original Excel files.

2\. Preserve the original SQLite database.

3\. Deduplicate identical records only in a separate cleaned dataset after review.

4\. Investigate conflicting financial records against authoritative sources.

5\. Document all cleaning and correction decisions.



\## 5. Status



\*\*Duplicate investigation: Completed\*\*



\*\*Data correction: Pending source verification\*\*



No original records were deleted or modified during this investigation.
