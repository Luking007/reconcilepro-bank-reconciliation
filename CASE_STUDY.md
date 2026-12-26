ReconcilePro — Automated Bank Reconciliation & Exception Management

Project Category: Finance Automation / Python Business Automation
Application: Streamlit
Deployment: Streamlit Community Cloud
Developer: Lukman Oyewo

Live Application: https://reconcilepro-lukman.streamlit.app
GitHub Repository: https://github.com/Luking007/reconcilepro-bank-reconciliation

---

1. Business Problem

Bank reconciliation is an essential financial control activity. However, manually comparing bank statements against accounting ledger records can be time-consuming and prone to human error.

Finance teams may need to identify:

- Transactions appearing in both records.
- Transactions with matching references but different amounts.
- Transactions appearing in the bank statement but missing from the ledger.
- Transactions appearing in the ledger but missing from the bank statement.
- Possible duplicate transactions.
- Invalid or incomplete transaction records.

ReconcilePro was developed to automate the initial comparison process, identify exceptions, and produce a structured reconciliation report for finance professionals.

2. Solution

ReconcilePro is a Python-based bank reconciliation and exception management application.

Users upload a bank statement and an accounting ledger, configure reconciliation parameters, and process both datasets.

The application:

- Validates and standardises transaction records.
- Identifies exact transaction matches.
- Supports fuzzy reference matching.
- Detects amount mismatches.
- Identifies unmatched transactions.
- Flags potential duplicates and validation issues.
- Calculates reconciliation and financial control indicators.
- Generates a downloadable Excel workbook containing nine worksheets.

The system supports financial review and decision-making. It does not autonomously approve transactions or replace authorised finance officers.

3. System Architecture

Technology Stack

- Python 3.12
- Pandas
- OpenPyXL
- RapidFuzz
- Streamlit
- Pytest
- Git and GitHub
- Streamlit Community Cloud

Processing Architecture

1. File Upload — accepts bank statement and accounting ledger files.
2. Data Loading — imports supported CSV and Excel files.
3. Data Cleaning — standardises transaction fields and column mappings.
4. Validation — checks transaction identifiers, dates, descriptions, references and amounts.
5. Duplicate Detection — identifies potential repeated records.
6. Transaction Matching — applies matching rules and date tolerance.
7. Exception Analysis — categorises unmatched and mismatched transactions.
8. Reporting — calculates reconciliation metrics and produces an Excel report.
9. Deployment — provides access through a web application.

Matching Priority

1. Exact reference and exact amount.
2. Exact reference with amount mismatch.
3. Fuzzy reference with exact amount, subject to matching constraints and review.

4. Core Features

Feature| Business purpose
File upload| Import financial records
Column mapping| Accommodate different source formats
Data validation| Identify incomplete or invalid records
Exact matching| Identify confirmed rule-based matches
Fuzzy matching| Highlight potential reference variations
Amount mismatch detection| Identify transactions requiring financial review
Unmatched transaction analysis| Identify missing counterpart records
Duplicate detection| Flag potentially repeated transactions
Excel reporting| Produce structured reconciliation evidence

5. Data Quality and Financial Controls

ReconcilePro includes controls designed to improve the reliability of reconciliation results.

These include:

- Required-column validation.
- Transaction date validation.
- Positive numeric amount validation.
- Transaction reference standardisation.
- Configurable date tolerance.
- Configurable fuzzy matching threshold.
- One-to-one transaction matching to prevent reusing a ledger record.
- Duplicate transaction detection.
- Transparent exception explanations.

Potential fuzzy matches and financial exceptions require human review before any accounting adjustments or approvals are made.

The project uses synthetic demonstration data rather than real customer banking information.

6. Results and Performance

The demonstration dataset contained seven bank transactions and six accounting ledger transactions.

Demonstration Results

Metric| Result
Bank transactions| 7
Ledger transactions| 6
Exact matches| 4
Fuzzy matches| 0
Amount mismatches| 1
Unmatched bank transactions| 2
Unmatched ledger transactions| 1
Potential duplicates| 0
Validation issues| 0
Match coverage| 57.1%
Net bank movement| 802,000
Net ledger movement| 622,000
Net bank-ledger variance| 180,000

The demonstration identified four exact matches and four open exception items: one amount mismatch, two unmatched bank transactions and one unmatched ledger transaction.

The net variance is a reconciliation indicator, not a confirmed financial loss.

The matching engine also supports fuzzy matching, which was separately tested using modified transaction references.

Automated Testing: 17 tests passed, covering reconciliation, column mapping, exception explanations and Excel reporting.

7. Excel Reporting Deliverable

ReconcilePro generates a downloadable Excel workbook containing nine worksheets:

1. Dashboard
2. Summary
3. Matched
4. Fuzzy_Matches
5. Amount_Mismatches
6. Unmatched_Bank
7. Unmatched_Ledger
8. Potential_Duplicates
9. Validation_Issues

The downloaded workbook was successfully opened and all nine worksheets were verified in both local and live deployment testing.

8. Screenshots and Demonstration

The project demonstration pack includes:

- "screenshots/01_app_overview.png"
- "screenshots/02_upload_workflow.png"
- "screenshots/03_reconciliation_results.png"
- "screenshots/04_exception_analysis.png"
- "screenshots/05_excel_dashboard.png"
- "screenshots/06_excel_summary.png"
- "screenshots/07_excel_detail_sheets.png"

These screenshots demonstrate the application's workflow, reconciliation results, exception analysis and downloadable reporting deliverable.

9. Lessons and Future Improvements

This project provided practical experience in:

- Building modular Python automation systems.
- Processing financial datasets using Pandas.
- Designing transaction matching algorithms.
- Implementing fuzzy matching with RapidFuzz.
- Building business-facing applications with Streamlit.
- Designing automated Excel reporting with OpenPyXL.
- Writing automated tests with Pytest.
- Publishing applications using GitHub and Streamlit Community Cloud.
- Designing exception handling and financial control workflows.

Potential Future Improvements

- Database integration and reconciliation history.
- Multi-user access and role-based permissions.
- Audit trail and approval workflows.
- Additional bank statement formats.
- Automated scheduled reconciliation.
- Email notifications for outstanding exceptions.
- Advanced transaction matching and configurable rules.

---

Project Conclusion

ReconcilePro demonstrates how Python can automate repetitive financial reconciliation activities, improve exception visibility and generate structured reporting deliverables.

The project combines data processing, validation, matching algorithms, business logic, automated testing, web application development and Excel reporting into one deployable solution.

The objective is not to replace financial judgement, but to make reconciliation work more structured, traceable and efficient.