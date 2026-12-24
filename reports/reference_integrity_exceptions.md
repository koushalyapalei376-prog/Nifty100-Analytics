\# Reference Integrity Exception Report



\*\*Project:\*\* Nifty100 Analytics

\*\*Date:\*\* 16 December 2026

\*\*Database:\*\* `db/nifty100.db`



\## 1. Overview



The 12 source datasets contain 12,892 records for 92 companies.



During foreign-key reference investigation, 438 unmatched company references were identified across seven tables.



\## 2. Unmatched Reference Summary



| Table | Unmatched Records |

|---|---:|

| Profit \& Loss | 99 |

| Balance Sheet | 85 |

| Cashflow | 96 |

| Financial Ratios | 24 |

| Documents | 128 |

| Pros \& Cons | 2 |

| Analysis | 4 |

| \*\*Total\*\* | \*\*438\*\* |



\## 3. Missing Company Tickers



The following eight tickers are absent from the original Companies master file:



\- ULTRACEMCO

\- UNIONBANK

\- UNITDSPR

\- VBL

\- VEDL

\- WIPRO

\- ZOMATO

\- ZYDUSLIFE



They are also absent from the original Sectors, Market Cap, Stock Prices and Peer Groups files.



WIPRO additionally appears in:

\- Analysis: 4 records.

\- Pros \& Cons: 2 records.



\## 4. Verified Ticker Mismatch



\*\*Source ticker:\*\* AGTL

\*\*Company master ticker:\*\* ATGL

\*\*Company:\*\* Adani Total Gas Ltd

\*\*Affected records:\*\* 7 (2018–2024)



The original Cashflow file contains AGTL, while Companies identifies the company as ATGL.



Proposed cleaning action: Map AGTL to ATGL in a documented cleaned dataset after validation. Preserve the original source file.



\## 5. Existing Database Constraint Findings



\- Primary-key constraints are not defined on the inspected tables.

\- Foreign-key constraints are not defined on the inspected tables.

\- `PRAGMA foreign\_key\_check` returning no rows does not prove referential integrity when constraints are absent.



\## 6. Recommended Actions



1\. Preserve all original Excel files.

2\. Maintain unmatched records in the raw database.

3\. Document missing company references.

4\. Verify missing company master information against authoritative source data.

5\. Apply the verified AGTL-to-ATGL mapping in the cleaned dataset.

6\. Design database primary-key and foreign-key constraints.

7\. Re-run all applicable data-quality checks after correction.



\## 7. Current Status



\*\*Completed:\*\* Source loading, initial duplicate investigation, unmatched-reference investigation and ticker mismatch verification.



\*\*Pending:\*\* Authoritative verification of missing company master records, schema correction, implementation of all 16 data-quality rules and final validation.



\*\*Conclusion:\*\* The identified source-level exceptions must be resolved or explicitly documented before the database can be considered fully validated.

\## DQ-03: Foreign-Key and Reference Integrity Verification



\*\*Verification date:\*\* 16 December 2026



\### Results



| Table | Unmatched records |

|---|---:|

| analysis | 4 |

| balancesheet | 85 |

| cashflow | 96 |

| documents | 128 |

| financial\_ratios | 24 |

| profitandloss | 99 |

| prosandcons | 2 |

| \*\*Total\*\* | \*\*438\*\* |



\### Missing company IDs



ULTRACEMCO, UNIONBANK, UNITDSPR, VBL, VEDL, WIPRO, ZOMATO and ZYDUSLIFE are absent from the companies master.



\### Ticker mismatch



Cashflow contains AGTL for 2018–2024. The companies master contains ATGL, but not AGTL.



\*\*Proposed mapping:\*\* AGTL → ATGL (Adani Total Gas Ltd.).



This mapping requires documented confirmation before applying it to a cleaned dataset.



\### Action



\- Preserve all 438 unmatched records.

\- Do not delete source records.

\- Verify missing companies against authoritative source data.

\- Apply only approved ticker mappings in a separate cleaned dataset.



\*\*DQ-03 investigation status: Completed.\*\*

\*\*Reference exceptions: Pending resolution.\*\*
