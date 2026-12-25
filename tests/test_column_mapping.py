import pandas as pd
import pytest

from src.reconciliation.cleaners import (
    standardize_uploaded_transactions,
)


def test_bank_file_accepts_custom_column_names():
    """Bank columns can be mapped to the standard structure."""

    raw = pd.DataFrame({
        "Transaction No": ["BNK-901"],
        "Value Date": ["2026-12-01"],
        "Particulars": ["Customer payment"],
        "Ref No": ["INV-901"],
        "Transaction Amount": ["150,000"],
        "Dr/Cr": ["CREDIT"],
    })

    mapping = {
        "transaction_id": "Transaction No",
        "transaction_date": "Value Date",
        "description": "Particulars",
        "reference": "Ref No",
        "amount": "Transaction Amount",
        "transaction_type": "Dr/Cr",
    }

    result = standardize_uploaded_transactions(
        raw,
        mapping,
        "BANK",
    )

    assert len(result) == 1
    assert result.iloc[0]["transaction_id"] == "BNK-901"
    assert result.iloc[0]["amount"] == 150000
    assert result.iloc[0]["reference"] == "INV-901"
    assert result.iloc[0]["source"] == "BANK"


def test_ledger_file_accepts_custom_column_names():
    """Ledger columns can be mapped to the standard structure."""

    raw = pd.DataFrame({
        "Journal No": ["LED-901"],
        "Posting Date": ["2026-12-01"],
        "Narrative": ["Customer receipt"],
        "Invoice Ref": ["INV-901"],
        "Value": [150000],
        "Dr/Cr Indicator": ["CREDIT"],
    })

    mapping = {
        "transaction_id": "Journal No",
        "transaction_date": "Posting Date",
        "description": "Narrative",
        "reference": "Invoice Ref",
        "amount": "Value",
        "transaction_type": "Dr/Cr Indicator",
    }

    result = standardize_uploaded_transactions(
        raw,
        mapping,
        "LEDGER",
    )

    assert result.iloc[0]["transaction_id"] == "LED-901"
    assert result.iloc[0]["amount"] == 150000
    assert result.iloc[0]["source"] == "LEDGER"


def test_mapping_rejects_missing_source_columns():
    """A selected column must exist in the uploaded file."""

    raw = pd.DataFrame({
        "Transaction No": ["BNK-901"],
    })

    mapping = {
        "transaction_id": "Transaction No",
        "transaction_date": "Missing Date",
        "description": "Details",
        "reference": "Reference",
        "amount": "Amount",
        "transaction_type": "Type",
    }

    with pytest.raises(ValueError, match="do not exist"):
        standardize_uploaded_transactions(
            raw,
            mapping,
            "BANK",
        )


def test_mapping_rejects_reused_columns():
    """One uploaded column cannot represent multiple transaction fields."""

    raw = pd.DataFrame({
        "Transaction No": ["BNK-901"],
        "Date": ["2026-12-01"],
        "Details": ["Payment"],
        "Amount": [150000],
        "Type": ["CREDIT"],
    })

    mapping = {
        "transaction_id": "Transaction No",
        "transaction_date": "Date",
        "description": "Details",
        "reference": "Details",
        "amount": "Amount",
        "transaction_type": "Type",
    }

    with pytest.raises(ValueError, match="different source column"):
        standardize_uploaded_transactions(
            raw,
            mapping,
            "BANK",
        )