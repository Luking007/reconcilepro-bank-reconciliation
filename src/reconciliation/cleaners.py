import pandas as pd


# Standard columns used by the reconciliation application.
STANDARD_COLUMNS = [
    "transaction_id",
    "transaction_date",
    "description",
    "reference",
    "amount",
    "transaction_type",
    "source",
]


def clean_text(
    values: pd.Series,
    uppercase: bool = False,
) -> pd.Series:
    """Remove unnecessary spaces and standardize text."""

    cleaned = values.astype("string").fillna("")
    cleaned = cleaned.str.strip()
    cleaned = cleaned.str.replace(r"\s+", " ", regex=True)

    if uppercase:
        cleaned = cleaned.str.upper()

    return cleaned


def clean_amounts(values: pd.Series) -> pd.Series:
    """Convert transaction amounts into numeric values."""

    cleaned = clean_text(values)
    cleaned = cleaned.str.replace(",", "", regex=False)

    return pd.to_numeric(cleaned, errors="coerce")


def standardize_transactions(
    data: pd.DataFrame,
    id_column: str,
    date_column: str,
    description_column: str,
    source: str,
) -> pd.DataFrame:
    """Convert bank or ledger records into the standard structure."""

    required_columns = [
        id_column,
        date_column,
        description_column,
        "reference",
        "amount",
        "transaction_type",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns for {source}: "
            f"{missing_columns}"
        )

    cleaned = pd.DataFrame(index=data.index)

    cleaned["transaction_id"] = clean_text(
        data[id_column]
    )

    cleaned["transaction_date"] = pd.to_datetime(
        data[date_column],
        errors="coerce",
    )

    cleaned["description"] = clean_text(
        data[description_column],
        uppercase=True,
    )

    cleaned["reference"] = clean_text(
        data["reference"],
        uppercase=True,
    )

    cleaned["amount"] = clean_amounts(
        data["amount"]
    )

    cleaned["transaction_type"] = clean_text(
        data["transaction_type"],
        uppercase=True,
    )

    cleaned["source"] = source

    return cleaned[STANDARD_COLUMNS]


def clean_bank_statement(data: pd.DataFrame) -> pd.DataFrame:
    """Standardize bank statement records."""

    return standardize_transactions(
        data=data,
        id_column="bank_transaction_id",
        date_column="transaction_date",
        description_column="narration",
        source="BANK",
    )


def clean_accounting_ledger(data: pd.DataFrame) -> pd.DataFrame:
    """Standardize accounting ledger records."""

    return standardize_transactions(
        data=data,
        id_column="ledger_entry_id",
        date_column="posting_date",
        description_column="description",
        source="LEDGER",
    )


def standardize_uploaded_transactions(
    data: pd.DataFrame,
    column_mapping: dict[str, str],
    source: str,
) -> pd.DataFrame:
    """
    Standardize uploaded transactions using user-selected columns.

    Required mapping keys:
        transaction_id
        transaction_date
        description
        reference
        amount
        transaction_type
    """

    required_fields = [
        "transaction_id",
        "transaction_date",
        "description",
        "reference",
        "amount",
        "transaction_type",
    ]

    # Confirm that every required field has a mapping.
    missing_mappings = [
        field
        for field in required_fields
        if field not in column_mapping
        or not column_mapping[field]
    ]

    if missing_mappings:
        raise ValueError(
            f"Missing column mappings: {missing_mappings}"
        )

    # Confirm that the selected columns exist.
    selected_columns = [
        column_mapping[field]
        for field in required_fields
    ]

    missing_columns = [
        column
        for column in selected_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Selected source columns do not exist: {missing_columns}"
        )

    # Prevent one source column from being reused.
    if len(set(selected_columns)) != len(selected_columns):
        raise ValueError(
            "Each required transaction field must use a different "
            "source column."
        )

    # Create the standardized dataset.
    cleaned = pd.DataFrame(index=data.index)

    cleaned["transaction_id"] = clean_text(
        data[column_mapping["transaction_id"]]
    )

    cleaned["transaction_date"] = pd.to_datetime(
        data[column_mapping["transaction_date"]],
        errors="coerce",
    )

    cleaned["description"] = clean_text(
        data[column_mapping["description"]],
        uppercase=True,
    )

    cleaned["reference"] = clean_text(
        data[column_mapping["reference"]],
        uppercase=True,
    )

    cleaned["amount"] = clean_amounts(
        data[column_mapping["amount"]]
    )

    cleaned["transaction_type"] = clean_text(
        data[column_mapping["transaction_type"]],
        uppercase=True,
    )

    cleaned["source"] = source.strip().upper()

    return cleaned[STANDARD_COLUMNS]