from src.reconciliation.loaders import load_tabular_file
from src.reconciliation.cleaners import (
    clean_bank_statement,
    clean_accounting_ledger,
)
from src.reconciliation.validators import validate_transactions
from src.reconciliation.duplicates import detect_duplicates
from src.reconciliation.matcher import match_transactions
from src.reconciliation.reporting import export_reconciliation_report


def main():

    # 1. Load the original Excel files.
    bank_raw = load_tabular_file(
        "data/input/bank_statement.xlsx"
    )

    ledger_raw = load_tabular_file(
        "data/input/accounting_ledger.xlsx"
    )

    # 2. Clean and standardize the records.
    bank = clean_bank_statement(bank_raw)
    ledger = clean_accounting_ledger(ledger_raw)

    # 3. Validate the transactions.
    bank_valid, bank_flagged = validate_transactions(bank)
    ledger_valid, ledger_flagged = validate_transactions(ledger)

    # 4. Detect potential duplicates.
    bank_unique, bank_duplicates = detect_duplicates(bank_valid)
    ledger_unique, ledger_duplicates = detect_duplicates(ledger_valid)

    # 5. Reconcile records that passed validation and duplicate screening.
    pairs, unmatched_bank, unmatched_ledger = match_transactions(
        bank_unique,
        ledger_unique,
        date_tolerance_days=3,
        reference_similarity_threshold=90,
    )

    # 6. Generate the Excel report.
    try:
        report_path = export_reconciliation_report(
            output_path="reports/reconciliation_report.xlsx",
            bank_data=bank,
            ledger_data=ledger,
            bank_valid=bank_valid,
            bank_flagged=bank_flagged,
            ledger_valid=ledger_valid,
            ledger_flagged=ledger_flagged,
            bank_duplicates=bank_duplicates,
            ledger_duplicates=ledger_duplicates,
            reconciled_pairs=pairs,
            unmatched_bank=unmatched_bank,
            unmatched_ledger=unmatched_ledger,
        )

    except PermissionError:
        print("\nREPORT GENERATION FAILED")
        print("=" * 40)
        print("The Excel report may currently be open.")
        print("Close reconciliation_report.xlsx and try again.")
        return

    # 7. Calculate reconciliation results.
    exact_matches = (
        pairs["reconciliation_status"] == "MATCHED"
    ).sum()

    fuzzy_matches = (
        pairs["reconciliation_status"] == "FUZZY_MATCH"
    ).sum()

    amount_mismatches = (
        pairs["reconciliation_status"] == "AMOUNT_MISMATCH"
    ).sum()

    # 8. Calculate duplicate counts.
    total_duplicates = (
        len(bank_duplicates) + len(ledger_duplicates)
    )

    # 9. Display the results.
    print("\nBANK RECONCILIATION COMPLETED")
    print("=" * 40)

    print(f"Bank transactions: {len(bank)}")
    print(f"Ledger transactions: {len(ledger)}")

    print(f"Valid bank records: {len(bank_valid)}")
    print(f"Flagged bank records: {len(bank_flagged)}")

    print(f"Valid ledger records: {len(ledger_valid)}")
    print(f"Flagged ledger records: {len(ledger_flagged)}")

    print(f"Potential duplicate bank records: {len(bank_duplicates)}")
    print(f"Potential duplicate ledger records: {len(ledger_duplicates)}")
    print(f"Total potential duplicates: {total_duplicates}")

    print(f"Exact matches: {exact_matches}")
    print(f"Fuzzy matches: {fuzzy_matches}")
    print(f"Amount mismatches: {amount_mismatches}")

    print(f"Unmatched bank records: {len(unmatched_bank)}")
    print(f"Unmatched ledger records: {len(unmatched_ledger)}")

    print("\nEXCEL REPORT GENERATED")
    print(report_path.resolve())


if __name__ == "__main__":
    try:
        main()

    except FileNotFoundError as error:
        print("\nINPUT FILE NOT FOUND")
        print("=" * 40)
        print(error)
        print("Check that both input files exist in data/input.")

    except PermissionError as error:
        print("\nFILE ACCESS ERROR")
        print("=" * 40)
        print(error)
        print("Check that the file is not locked or restricted.")

    except ValueError as error:
        print("\nINPUT DATA ERROR")
        print("=" * 40)
        print(error)
        print("Check the file format and required transaction columns.")