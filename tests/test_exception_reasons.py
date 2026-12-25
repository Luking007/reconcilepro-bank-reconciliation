import pandas as pd

from src.reconciliation.matcher import match_transactions


def test_unmatched_transactions_explain_date_difference():
    """Both sides should explain when matching dates exceed tolerance."""

    bank = pd.DataFrame({
        "transaction_id": ["BNK-001"],
        "transaction_date": pd.to_datetime(["2026-11-01"]),
        "reference": ["INV-1001"],
        "amount": [100000],
        "transaction_type": ["CREDIT"],
    })

    ledger = pd.DataFrame({
        "transaction_id": ["LED-001"],
        "transaction_date": pd.to_datetime(["2026-11-10"]),
        "reference": ["INV-1001"],
        "amount": [100000],
        "transaction_type": ["CREDIT"],
    })

    pairs, unmatched_bank, unmatched_ledger = match_transactions(
        bank,
        ledger,
        date_tolerance_days=3,
    )

    assert len(pairs) == 0

    assert len(unmatched_bank) == 1
    assert len(unmatched_ledger) == 1

    assert "date difference" in (
        unmatched_bank.iloc[0]["reconciliation_reason"].lower()
    )

    assert "date difference" in (
        unmatched_ledger.iloc[0]["reconciliation_reason"].lower()
    )

    assert unmatched_bank.iloc[0]["recommended_action"] != ""
    assert unmatched_ledger.iloc[0]["recommended_action"] != ""