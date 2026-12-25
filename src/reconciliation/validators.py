import pandas as pd


VALID_TRANSACTION_TYPES = {"CREDIT", "DEBIT"}


def validate_transactions(
    data: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Separate valid transactions from records containing validation errors.

    Returns:
        valid_records: Records that passed validation.
        flagged_records: Records containing one or more validation errors.
    """

    required_columns = [
        "transaction_id",
        "transaction_date",
        "description",
        "reference",
        "amount",
        "transaction_type",
        "source",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing standardized columns: {missing_columns}"
        )

    checked = data.copy()

    # Identify validation problems.
    checked["validation_errors"] = ""

    def add_error(mask: pd.Series, message: str) -> None:
        checked.loc[mask, "validation_errors"] += (
            message + "; "
        )

    add_error(
        checked["transaction_id"].isna()
        | checked["transaction_id"].str.strip().eq(""),
        "Missing transaction ID",
    )

    add_error(
        checked["transaction_date"].isna(),
        "Invalid or missing transaction date",
    )

    add_error(
        checked["description"].isna()
        | checked["description"].str.strip().eq(""),
        "Missing description",
    )

    add_error(
        checked["reference"].isna()
        | checked["reference"].str.strip().eq(""),
        "Missing reference",
    )

    add_error(
        checked["amount"].isna()
        | checked["amount"].le(0),
        "Missing, invalid or non-positive amount",
    )

    add_error(
        ~checked["transaction_type"].isin(
            VALID_TRANSACTION_TYPES
        ),
        "Unsupported transaction type",
    )

    # Separate valid and flagged records.
    valid_mask = checked["validation_errors"].eq("")

    valid_records = checked.loc[valid_mask].copy()
    flagged_records = checked.loc[~valid_mask].copy()

    return valid_records, flagged_records