ReconcilePro

Automated Bank & Ledger Reconciliation System

ReconcilePro is a Python-based financial operations automation application designed to help finance teams reconcile bank statements against accounting ledger records, identify discrepancies, investigate exceptions, and generate structured Excel management reports.

Automate reconciliation. Identify exceptions. Improve financial visibility.

🚀 Live Application

Try ReconcilePro:
https://reconcilepro-lukman.streamlit.app

Source Code:
https://github.com/Luking007/reconcilepro-bank-reconciliation

Application Preview

"ReconcilePro Application Overview" (screenshots/01_app_overview.png)

"Reconciliation Results" (screenshots/03_reconciliation_results.png)

1. Business Problem

Manual bank reconciliation can be time-consuming and prone to errors. Finance teams need a consistent way to identify matching transactions, investigate discrepancies, and monitor unresolved exceptions.

ReconcilePro automates key stages of this workflow while keeping exception investigation and final financial approval under human control.

2. Key Features

- Bank statement and accounting ledger uploads.
- CSV and Excel file support.
- Automatic transaction column mapping suggestions.
- Transaction validation and data quality checks.
- Exact and fuzzy reference matching.
- Configurable transaction date tolerance.
- Amount mismatch detection.
- Potential duplicate detection.
- Unmatched transaction investigation.
- Recommended exception actions.
- Financial reconciliation indicators.
- Downloadable Excel management reports.
- Interactive Streamlit interface.

3. Technology Stack

Technology| Purpose
Python 3.12| Core application
Pandas| Data processing
Streamlit| Web application interface
OpenPyXL| Excel processing and reporting
RapidFuzz| Fuzzy reference matching
Pytest| Automated testing
Git & GitHub| Version control and source management

4. Matching Logic

The matching engine prioritizes:

1. Exact reference and exact amount.
2. Exact reference with an amount mismatch.
3. Fuzzy reference with an exact amount, subject to the configured similarity threshold.

Transaction type and date tolerance are also considered.

The system applies one-to-one matching controls to prevent a ledger transaction from being reused across multiple bank matches.

Fuzzy matches and exceptions are separated for human investigation.

5. Reconciliation Workflow

1. Upload bank statement and accounting ledger.
2. Map and standardise transaction columns.
3. Validate transaction records.
4. Detect potential duplicate records.
5. Execute transaction matching.
6. Identify discrepancies and unmatched transactions.
7. Review reconciliation results.
8. Download the Excel management report.

6. Excel Reporting Deliverable

ReconcilePro generates a downloadable Excel workbook containing nine worksheets:

Worksheet| Purpose
Dashboard| Management-level reconciliation overview
Summary| Reconciliation summary
Matched| Exact transaction matches
Fuzzy_Matches| Potential reference matches
Amount_Mismatches| Transactions with amount differences
Unmatched_Bank| Unmatched bank transactions
Unmatched_Ledger| Unmatched ledger transactions
Potential_Duplicates| Potential repeated records
Validation_Issues| Invalid or incomplete records

The downloadable workbook was tested successfully in both local and deployed environments.

7. Project Structure

bank-reconciliation-automation/
│
├── app.py
├── run_reconciliation.py
├── requirements.txt
├── pytest.ini
├── README.md
├── CASE_STUDY.md
├── MARKETPLACE_POSITIONING.md
├── .gitignore
│
├── data/
│   ├── input/
│   └── sample/
│       ├── bank_statement.csv
│       └── accounting_ledger.csv
│
├── reports/
│
├── screenshots/
│   ├── 01_app_overview.png
│   ├── 02_upload_workflow.png
│   ├── 03_reconciliation_results.png

│   ├── 04_exception_analysis.png
│   ├── 05_excel_dashboard.png
│   ├── 06_excel_summary.png
│   └── 07_excel_detail_sheets.png
│
├── src/
│   └── reconciliation/
│       ├── init.py
│       ├── cleaners.py
│       ├── duplicates.py
│       ├── loaders.py
│       ├── matcher.py
│       ├── reporting.py
│       └── validators.py
│
└── tests/
    ├── test_column_mapping.py
    ├── test_exception_reasons.py
    ├── test_reconciliation.py
    └── test_reporting.py

8. Installation and Setup

Requirements

- Python 3.12
- pip
- Git

Clone the repository

git clone https://github.com/Luking007/reconcilepro-bank-reconciliation.git
cd reconcilepro-bank-reconciliation

Install dependencies

pip install -r requirements.txt

Run the application

python -m streamlit run app.py

Open the local URL displayed in your terminal.

Upload the demonstration files from "data/sample/" to test the application.

9. Demonstration Results

The included synthetic dataset contains seven bank transactions and six accounting ledger transactions.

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

The sample amount mismatch involves a 10,000 difference between the bank statement and accounting ledger.

These are synthetic demonstration results, not real financial performance figures.

10. Automated Testing

The project includes automated tests covering:

- Transaction reconciliation.
- Column mapping.
- Exception explanations.
- Excel report generation.

Latest verified test result:

17 passed

The application and downloadable Excel report were also tested successfully in the deployed Streamlit environment.

11. Financial Control and Data Governance

ReconcilePro is designed as a reconciliation and exception-investigation aid.

It does not independently authorise financial adjustments or approve transactions.

Finance personnel remain responsible for investigating exceptions, verifying supporting documentation, and approving reconciliation outcomes.

This portfolio version is a demonstration application, not a production-certified financial system. Confidential client or company financial records must not be uploaded to the publicly accessible demonstration deployment.

12. Future Improvements

- User authentication and role-based access control.
- Audit trails and review-approval workflows.
- Historical reconciliation tracking.
- Enhanced exception investigation.
- Secure production deployment.
- Scheduled reconciliation automation.
- Database integration.

Author

Lukman Oyewo

- GitHub: https://github.com/Luking007
- LinkedIn: https://www.linkedin.com/in/oyewo-lukman/

---

ReconcilePro demonstrates how Python-based automation can make financial reconciliation more structured, transparent, and efficient.
