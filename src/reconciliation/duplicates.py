import pandas as pd


REQUIRED_COLUMNS = [
    "transaction_id",
    "transaction_date",
    "reference",
    "amount",
    "transaction_type",
    "source",
]


def detect_duplicates(
    data: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Identify potential duplicate transactions within a source.

    Duplicate rules:
        1. The same transaction ID appears more than once.
        2. The same source, date, reference, amount and transaction
           type appear more than once.

    The first occurrence is retained for reconciliation.
    Subsequent occurrences are isolated for manual review.

    Returns:
        unique_records: Records eligible for further processing.
        duplicate_records: Potential duplicates with explanations.
    """

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns for duplicate detection: "
            f"{missing_columns}"
        )

    records = data.reset_index(drop=True).copy()

    seen_ids = {}
    seen_fingerprints = {}

    unique_positions = []
    duplicate_positions = []
    duplicate_reasons = []
    duplicate_original_ids = []

    for position, row in records.iterrows():

        transaction_id = str(row["transaction_id"]).strip()
        source = str(row["source"]).strip().upper()

        # Rule 1: Check for an already-used transaction ID.
        id_key = (source, transaction_id)

        if id_key in seen_ids:

            duplicate_positions.append(position)

            duplicate_reasons.append(
                "Repeated transaction ID within the same source."
            )

            duplicate_original_ids.append(
                seen_ids[id_key]
            )

            continue

        # Build a fingerprint from the transaction details.
        transaction_date = pd.Timestamp(
            row["transaction_date"]
        ).date()

        reference = str(row["reference"]).strip().upper()

        amount = float(row["amount"])

        transaction_type = str(
            row["transaction_type"]
        ).strip().upper()

        fingerprint = (
            source,
            transaction_date,
            reference,
            amount,
            transaction_type,
        )

        # Rule 2: Check for identical transaction details.
        if fingerprint in seen_fingerprints:

            duplicate_positions.append(position)

            duplicate_reasons.append(
                "Same source, date, reference, amount and "
                "transaction type as an earlier record."
            )

            duplicate_original_ids.append(
                seen_fingerprints[fingerprint]
            )

            continue

        # Retain the first occurrence.
        unique_positions.append(position)

        seen_ids[id_key] = transaction_id
        seen_fingerprints[fingerprint] = transaction_id

    # Create the records eligible for further processing.
    unique_records = records.loc[
        unique_positions
    ].copy().reset_index(drop=True)

    # Create the potential duplicate review records.
    duplicate_records = records.loc[
        duplicate_positions
    ].copy().reset_index(drop=True)

    duplicate_records["duplicate_reason"] = duplicate_reasons

    duplicate_records["duplicate_of_transaction_id"] = (
        duplicate_original_ids
    )

    return unique_records, duplicate_records