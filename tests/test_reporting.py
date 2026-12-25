import pandas as pd

from src.reconciliation.reporting import (
    amount_total,
    signed_transaction_total,
)


def test_signed_transaction_total():
    """Credits are positive and debits are negative."""

    transactions = pd.DataFrame({
        "amount": [150000, 87500, 500],
        "transaction_type": ["CREDIT", "CREDIT", "DEBIT"],
    })

    result = signed_transaction_total(transactions)

    assert result == 237000


def test_amount_total_calculates_gross_value():
    """Gross totals use absolute values and ignore missing amounts."""

    transactions = pd.DataFrame({
        "amount": [150000, -10000, None],
    })

    result = amount_total(transactions)

    assert result == 160000


def test_signed_transaction_total_handles_empty_data():
    """An empty transaction dataset must return zero."""

    transactions = pd.DataFrame(
        columns=["amount", "transaction_type"]
    )

    result = signed_transaction_total(transactions)

    assert result == 0