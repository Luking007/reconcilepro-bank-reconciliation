# ReconcilePro

## Automated Bank & Ledger Reconciliation System

ReconcilePro is a Python-based financial operations automation application designed to help finance teams reconcile bank statements against accounting ledger records, identify discrepancies, investigate exceptions, and generate professional management reports.

## 1. Business Problem

Manual bank reconciliation can be time-consuming and prone to errors. Finance teams need a consistent way to identify matching transactions, investigate discrepancies, and monitor unresolved exceptions.

ReconcilePro automates key stages of this workflow while keeping exception investigation and final financial approval under human control.

## 2. Key Features

- Bank statement and accounting ledger uploads.
- CSV and Excel file support.
- Automatic transaction column mapping suggestions.
- Transaction validation and data quality checks.
- Exact and fuzzy reference matching.
- Transaction date tolerance settings.
- Amount mismatch detection.
- Potential duplicate detection.
- Unmatched transaction investigation.
- Recommended exception actions.
- Downloadable Excel management reports.
- Streamlit-based interactive interface.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Core application |
| Pandas | Data processing |
| Streamlit | User interface |
| OpenPyXL | Excel processing and reporting |
| RapidFuzz | Fuzzy reference matching |
| Pytest | Automated testing |

## 4. Matching Logic

The matching engine prioritizes:

1. Exact reference and exact amount.
2. Exact reference with an amount mismatch.
3. Fuzzy reference with an exact amount, subject to the configured similarity threshold.

Transaction type and date tolerance are also considered.

Fuzzy matches and exceptions are separated for human investigation.

## 5. Project Structure

bank-reconciliation-automation/
|
|-- app.py
|-- run_reconciliation.py
|-- requirements.txt
|-- pytest.ini
|-- README.md
|-- .gitignore
|
|-- data/
|   |-- input/
|   |-- sample/
|       |-- bank_statement.csv
|       |-- accounting_ledger.csv
|
|-- reports/
|
|-- src/
|   |-- reconciliation/
|       |-- cleaners.py
|       |-- duplicates.py
|       |-- loaders.py
|       |-- matcher.py
|       |-- reporting.py
|       |-- validators.py
|
|-- tests/
    |-- test_column_mapping.py
    |-- test_exception_reasons.py
    |-- test_reconciliation.py
    |-- test_reporting.py
## 6. Installation

Clone the repository and enter the project directory.

Install dependencies:

pip install -r requirements.txt
## 7. Run the Application

python -m streamlit run app.py
Open the local URL displayed in your terminal.

Upload the demonstration files from data/sample/ to test the application.

## 8. Demonstration Results

The included synthetic dataset contains:

| Metric | Result |
|---|---:|
| Bank transactions | 7 |
| Ledger transactions | 6 |
| Exact matches | 4 |
| Fuzzy matches | 0 |
| Amount mismatches | 1 |
| Unmatched bank transactions | 2 |
| Unmatched ledger transactions | 1 |
| Potential duplicates | 0 |
| Validation issues | 0 |
| Match coverage | 57.1% |
| Net bank-ledger variance | 180,000 |

The sample amount mismatch involves a 10,000 difference between the bank statement and accounting ledger.

These figures are demonstration results, not real financial performance figures.

## 9. Testing

Run the automated test suite:

pytest -q
Latest verified result: 17 tests passed.

## 10. Financial Control and Data Governance

ReconcilePro is designed as a reconciliation and exception-investigation aid.

It does not independently authorize financial adjustments or approve transactions.

Finance personnel remain responsible for investigating exceptions, verifying supporting documentation, and approving reconciliation outcomes.

This portfolio version is a demonstration application, not a production-certified financial system. Confidential client or company financial records must not be uploaded to a publicly accessible deployment.

## 11. Future Improvements

- User authentication and role-based access control.
- Audit trails and review-approval workflows.
- Historical reconciliation tracking.
- Enhanced exception investigation.
- Secure cloud deployment.
- Scheduled reconciliation automation.

## Author

Lukman Oyewo

GitHub: https://github.com/Luking007

LinkedIn: https://www.linkedin.com/in/oyewo-lukman/

