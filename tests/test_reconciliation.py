import pandas as pd
import pytest

from src.reconciliation.validators import validate_transactions
from src.reconciliation.matcher import match_transactions
from src.reconciliation.duplicates import detect_duplicates


def make_transactions(records):
    """Create a standard transaction DataFrame for testing."""

    data = pd.DataFrame(
        records,
        columns=[
            "transaction_id",
            "transaction_date",
            "reference",
            "amount",
            "transaction_type",
        ],
    )

    data["transaction_date"] = pd.to_datetime(
        data["transaction_date"]
    )

    return data


def test_validator_flags_invalid_amount():
    """Invalid amounts must be separated from valid records."""

    data = pd.DataFrame({
        "transaction_id": ["BNK-001", "BNK-002"],
        "transaction_date": [
            pd.Timestamp("2026-11-01"),
            pd.Timestamp("2026-11-02"),
        ],
        "description": ["CUSTOMER PAYMENT", "TEST PAYMENT"],
        "reference": ["INV-001", "INV-002"],
        "amount": [100000.0, float("nan")],
        "transaction_type": ["CREDIT", "CREDIT"],
        "source": ["BANK", "BANK"],
    })

    valid, flagged = validate_transactions(data)

    assert len(valid) == 1
    assert len(flagged) == 1
    assert flagged.iloc[0]["transaction_id"] == "BNK-002"
    assert "amount" in flagged.iloc[0]["validation_errors"].lower()


def test_validator_rejects_missing_columns():
    """Missing required columns must raise a clear error."""

    incomplete_data = pd.DataFrame({
        "transaction_id": ["BNK-001"]
    })

    with pytest.raises(ValueError):
        validate_transactions(incomplete_data)


def test_matcher_identifies_matches_and_exceptions():
    """Identify exact matches, amount discrepancies and unmatched records."""

    bank = make_transactions([
        ("BNK-001", "2026-11-01", "INV-001", 100000, "CREDIT"),
        ("BNK-002", "2026-11-02", "INV-002", 120000, "CREDIT"),
        ("BNK-003", "2026-11-03", "INV-003", 50000, "DEBIT"),
    ])

    ledger = make_transactions([
        ("LED-001", "2026-11-01", "INV-001", 100000, "CREDIT"),
        ("LED-002", "2026-11-02", "INV-002", 110000, "CREDIT"),
        ("LED-003", "2026-11-03", "INV-004", 75000, "DEBIT"),
    ])

    pairs, unmatched_bank, unmatched_ledger = match_transactions(
        bank, ledger
    )

    assert len(pairs) == 2

    assert set(pairs["reconciliation_status"]) == {
        "MATCHED",
        "AMOUNT_MISMATCH",
    }

    assert len(unmatched_bank) == 1
    assert len(unmatched_ledger) == 1


def test_ledger_transaction_cannot_be_used_twice():
    """One ledger transaction must not match multiple bank transactions."""

    bank = make_transactions([
        ("BNK-001", "2026-11-01", "INV-001", 100000, "CREDIT"),
        ("BNK-002", "2026-11-01", "INV-001", 100000, "CREDIT"),
    ])

    ledger = make_transactions([
        ("LED-001", "2026-11-01", "INV-001", 100000, "CREDIT"),
    ])

    pairs, unmatched_bank, unmatched_ledger = match_transactions(
        bank, ledger
    )

    assert len(pairs) == 1
    assert len(unmatched_bank) == 1
    assert len(unmatched_ledger) == 0


def test_matcher_respects_date_tolerance():
    """Transactions outside the permitted date range remain unmatched."""

    bank = make_transactions([
        ("BNK-001", "2026-11-01", "INV-001", 100000, "CREDIT"),
    ])

    ledger = make_transactions([
        ("LED-001", "2026-11-10", "INV-001", 100000, "CREDIT"),
    ])

    pairs, unmatched_bank, unmatched_ledger = match_transactions(
        bank,
        ledger,
        date_tolerance_days=3,
    )

    assert len(pairs) == 0
    assert len(unmatched_bank) == 1
    assert len(unmatched_ledger) == 1


def test_matcher_identifies_fuzzy_reference_match():
    """Similar references can match when other checks agree."""

    bank = make_transactions([
        ("BNK-001", "2026-11-01", "INV-1001", 150000, "CREDIT"),
    ])

    ledger = make_transactions([
        ("LED-001", "2026-11-02", "INV1001", 150000, "CREDIT"),
    ])

    pairs, unmatched_bank, unmatched_ledger = match_transactions(
        bank,
        ledger,
        date_tolerance_days=3,
        reference_similarity_threshold=90,
    )

    assert len(pairs) == 1
    assert pairs.iloc[0]["reconciliation_status"] == "FUZZY_MATCH"
    assert pairs.iloc[0]["match_method"] == "FUZZY_REFERENCE"
    assert pairs.iloc[0]["reference_similarity"] >= 90

    assert len(unmatched_bank) == 0
    assert len(unmatched_ledger) == 0


def test_detector_identifies_repeated_transactions():
    """Repeated transaction details should be flagged."""

    data = pd.DataFrame({
        "transaction_id": ["BNK-001", "BNK-002", "BNK-003"],
        "transaction_date": pd.to_datetime([
            "2026-11-01",
            "2026-11-01",
            "2026-11-05",
        ]),
        "reference": ["INV-1001", "INV-1001", "INV-1001"],
        "amount": [150000, 150000, 150000],
        "transaction_type": ["CREDIT", "CREDIT", "CREDIT"],
        "source": ["BANK", "BANK", "BANK"],
    })

    unique, duplicates = detect_duplicates(data)

    assert len(unique) == 2
    assert len(duplicates) == 1
    assert duplicates.iloc[0]["transaction_id"] == "BNK-002"
    assert duplicates.iloc[0]["duplicate_of_transaction_id"] == "BNK-001"


def test_detector_identifies_repeated_transaction_id():
    """Repeated IDs must be flagged even when other details differ."""

    data = pd.DataFrame({
        "transaction_id": ["BNK-001", "BNK-001"],
        "transaction_date": pd.to_datetime([
            "2026-11-01",
            "2026-11-02",
        ]),
        "reference": ["INV-1001", "INV-1002"],
        "amount": [150000, 200000],
        "transaction_type": ["CREDIT", "CREDIT"],
        "source": ["BANK", "BANK"],
    })

    unique, duplicates = detect_duplicates(data)

    assert len(unique) == 1
    assert len(duplicates) == 1

    assert (
        duplicates.iloc[0]["duplicate_reason"]
        == "Repeated transaction ID within the same source."
    )


def test_detector_preserves_transactions_on_different_dates():
    """Same reference and amount on different dates are not duplicates."""

    data = pd.DataFrame({
        "transaction_id": ["BNK-001", "BNK-007"],
        "transaction_date": pd.to_datetime([
            "2026-11-01",
            "2026-11-05",
        ]),
        "reference": ["INV-1001", "INV-1001"],
        "amount": [150000, 150000],
        "transaction_type": ["CREDIT", "CREDIT"],
        "source": ["BANK", "BANK"],
    })

    unique, duplicates = detect_duplicates(data)

    assert len(unique) == 2
    assert len(duplicates) == 0