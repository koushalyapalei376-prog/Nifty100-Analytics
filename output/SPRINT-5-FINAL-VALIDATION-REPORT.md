# NIFTY 100 ANALYTICS

## Sprint 5 - Final Validation Report

**Sprint:** 5 - Intelligence, NLP & PDF Reports
**Duration:** Day 29-35
**Target:** 70 Story Points
**Deadline:** 30 December 2026
**Validation date:** 24 December 2026

---

## 1. Executive Summary

Sprint 5 implementation has been completed across NLP-based financial insight generation, cash-flow intelligence, capital allocation analysis, company tearsheets, sector reports and portfolio reporting.

The major analytical outputs have been generated and subjected to additional validation.

The current validation confirms:
- 36 automated tests passed.
- 91 individual company PDFs generated and verified.
- All 91 company PDFs exceed 30 KB and contain exactly two pages.
- All 11 sector-related PDFs passed content validation.
- Portfolio PDF generated and verified with 92 pages.
- Portfolio cover-page eligible-company count corrected to 91.

The strict requirement of 92 individual company PDFs remains unmet because Jio Financial Services (JIOFIN) has insufficient annual financial history.

**Overall status: Implementation completed with documented exceptions. Final exit criteria are not yet fully satisfied.**

## 2. Day-wise Deliverables

### Day 29 - NLP Financial Parser

- Created `src/nlp/parser.py`.
- Parsed financial growth and performance metrics from `analysis.xlsx`.
- Generated:
  - `analysis_parsed.csv`
  - `parse_failures.csv`
  - `cagr_manual_review.csv`
- Input records: 20.
- Parsed values: 65.
- Parse failures: 15.
- Manual review flags: 0.

**Limitation:** Cross-validation coverage should be extended to stock price CAGR and ROE before claiming all requested metrics are independently validated.

### Day 30 - Pros and Cons Generator

- Created `src/nlp/pros_cons_generator.py`.
- Generated 801 financial insights.
- Pro insights: 563.
- Con insights: 238.
- Companies covered: 92.
- Companies missing pros: 0.
- Companies missing cons: 0.
- Minimum confidence: 61%.

**Limitation:** This is a rule-based financial insight generator, not a trained NLP model.

Output: `output/pros_cons_generated.csv`

### Day 31 - Cash Flow Intelligence

Created `src/analytics/cashflow_kpis.py`.

Results:

| Metric | Result |
|---|---:|
| Companies analysed | 92 |
| High Quality | 67 |
| Moderate | 11 |
| Accrual Risk | 13 |
| Insufficient CFO/PAT data | 1 |
| Distress alerts | 146 |
| Deleveraging companies | 68 |
| Data-quality audit records | 181 |

Generated:

- `output/cashflow_intelligence.xlsx`
- `output/distress_alerts.csv`
- `output/cashflow_data_quality_audit.csv`

**Methodology limitation:** CapEx intensity uses absolute investing cash flow divided by sales as a proxy, not actual capital expenditure.

### Day 32 - Capital Allocation Intelligence

Created `src/analytics/capital_allocation.py`.

Verified results:

| Metric | Result |
|---|---:|
| Companies | 92 |
| Annual company-year records | 1,171 |
| Pattern changes | 594 |
| Insufficient-data companies | 0 |
| Duplicate audit records | 181 |

Latest pattern distribution:

| Pattern | Companies |
|---|---:|
| Debt Reduction | 57 |
| Capital Restructuring | 15 |
| Growth Investing | 11 |
| Balanced Allocation | 5 |
| Asset Expansion | 4 |
| Shareholder Returns | 0 |
| Cash Conservation | 0 |
| Acquisition / Investment Focus | 0 |

The duplicate audit issue involving ADANIPORTS TTM was corrected and verified.

Generated:

- `output/capital_allocation_analysis.xlsx`
- `output/pattern_changes.csv`
- `output/capital_allocation_data_quality_audit.csv`

Updated:

- `output/cashflow_intelligence.xlsx`

### Day 33 - Company Tearsheet PDFs

Created `src/reports/tearsheet.py`.

Generated and visually reviewed five sample reports:

- TCS
- HDFCBANK
- RELIANCE
- SUNPHARMA
- TATASTEEL

All five sample PDFs:
- Contain exactly two pages.
- Exceed 30 KB.
- Passed visual review.

**Known presentation limitations:** The cash-flow waterfall is represented by a basic cash-flow bar chart. The ROE/ROCE chart and balance-sheet composition chart have simplified implementations.

### Day 34 - Batch Company and Sector Reports

Created `src/reports/batch_reports.py`.

Company report verification:

| Metric | Verified result |
|---|---:|
| Company PDFs generated | 91 |
| Company PDFs skipped | 1 |
| Company PDFs below 30 KB | 0 |
| Company PDFs with exactly two pages | 91 |

All 91 generated company PDFs passed the size and page-count checks.

**Documented exception:** Jio Financial Services (JIOFIN) was skipped because it has fewer than three distinct annual financial periods.

Sector report verification:

| Metric | Verified result |
|---|---:|
| Sector-related PDFs | 11 |
| PDFs passing content validation | 11 |
| Broad-sector reports | 10 |
| Overall sector overview reports | 1 |

All 11 PDFs passed the content check, confirming meaningful extracted text and the expected company coverage information.

Generated:
- 10 broad-sector reports.
- 1 overall sector overview.

Output folders:
- `output/tearsheets/`
- `output/sector_reports/`

### Day 35 - Portfolio Report

Created `src/reports/portfolio_report.py`.

Generated:
- `output/nifty100_portfolio_report.pdf`

Latest verification:

| Metric | Verified result |
|---|---:|
| PDF file size | 150,864 bytes |
| Total pages | 92 |
| Cover page | 1 |
| Company summary pages | 91 |
| Companies in database | 92 |
| Companies with eligible annual history | 91 |
| Skipped companies | 1 |

The portfolio cover-page placeholder has been corrected. It now displays the actual eligible annual-history count: 91.

**Documented exception:** Jio Financial Services is excluded because it has fewer than three distinct annual financial periods.

## 3. Cash Flow Data-Quality Exceptions

The cash-flow workbook contains 92 company records and 17 columns.

Thirty missing values were identified and investigated.

| Company / Field | Missing values | Explanation |
|---|---:|---|
| ATGL cash-flow fields | 5 | No cash-flow records in the database |
| SBIN latest borrowings | 1 | No balance-sheet records in the database |
| Deleveraging year | 24 | No qualifying year found or not assessed |
| **Total** | **30** | **Documented** |

Additional observation: ATGL has two conflicting balance-sheet records for 2024. The duplicate audit records this issue; conflicting annual records are excluded from clean calculations.

No artificial financial values were inserted to fill these gaps.

## 4. Automated Test and Report Validation

Automated test execution:

Command: `python -m pytest tests -v`

**Result: 36 passed in 4.35 seconds.**

PDF validation:
- 91 individual company PDFs verified.
- All 91 company PDFs exceed 30 KB.
- All 91 company PDFs contain exactly two pages.
- 11 sector-related PDFs passed content validation.
- Portfolio PDF exists and contains 92 pages.
- Portfolio cover displays 91 eligible companies.

## 5. Sprint 5 Exit Criteria Assessment

| Exit criterion | Latest status |
|---|---|
| Pros and cons generated for all 92 companies | Completed |
| Minimum confidence above 60% | Completed |
| Cash-flow workbook covers 92 companies | Completed |
| Cash-flow data-quality audit | Completed |
| Capital allocation for all 92 companies | Completed |
| Capital allocation duplicate audit | Completed |
| Five sample tearsheets visually reviewed | Completed |
| 92 individual company PDFs | Not met - 91 generated |
| All generated company PDFs above 30 KB | Completed - 91/91 |
| All generated company PDFs exactly two pages | Completed - 91/91 |
| Eleven sector-related PDFs | Completed - 11/11 content checks passed |
| Portfolio PDF generated | Completed - 92 pages |
| Portfolio cover eligible-company count | Completed - 91 displayed correctly |
| Automated test suite | Completed - 36/36 passed |

## 6. Outstanding Improvements

1. Generate a JIOFIN report when sufficient annual financial history becomes available, or obtain and document an approved exception.
2. Extend parser cross-validation to stock price CAGR and ROE.
3. Replace the investing-cash-flow proxy with actual CapEx where reliable source data is available.
4. Review the simplified financial charts before final production sign-off.
5. Perform final business-level and financial-content review of generated reports.

## 7. Final Assessment

Sprint 5 has delivered its core intelligence and reporting components.

The project includes:
- Financial NLP parsing and rule-based pros/cons generation.
- Cash-flow quality and distress analysis.
- Eight-pattern capital allocation classification.
- Company-level financial tearsheets.
- Sector-level PDF reporting.
- Consolidated portfolio reporting.
- Data-quality audits and exception documentation.
- Automated test and PDF validation evidence.

**Final status: Implementation completed with outstanding validation and eligibility exceptions.**

The automated test suite and currently generated PDF deliverables passed the checks documented above. However, the strict 92-company PDF requirement remains unmet because JIOFIN has insufficient annual financial history.

Final Sprint 5 sign-off should be granted only after the JIOFIN exception is formally approved or the missing report is generated when sufficient data becomes available, and the remaining analytical limitations are reviewed.
