import pandas as pd
from rapidfuzz.fuzz import ratio


REQUIRED_COLUMNS = [
    "transaction_id",
    "transaction_date",
    "reference",
    "amount",
    "transaction_type",
]

PAIR_COLUMNS = [
    "bank_transaction_id",
    "ledger_entry_id",
    "bank_reference",
    "ledger_reference",
    "transaction_type",
    "bank_date",
    "ledger_date",
    "bank_amount",
    "ledger_amount",
    "date_difference_days",
    "amount_difference",
    "reference_similarity",
    "match_method",
    "reconciliation_status",
]


def diagnose_unmatched(
    target_row: pd.Series,
    comparison_data: pd.DataFrame,
    used_positions: set,
    date_tolerance_days: int,
    reference_similarity_threshold: int,
) -> tuple[str, str]:
    """
    Explain why a transaction could not be reconciled automatically.

    Returns:
        reason: A description of the exception.
        action: A suggested manual review action.
    """

    target_reference = str(
        target_row["reference"]
    ).strip().upper()

    # Find transactions with the same reference.
    reference_candidates = [
        (position, row)
        for position, row in comparison_data.iterrows()
        if str(row["reference"]).strip().upper()
        == target_reference
    ]

    # CASE 1: No exact reference exists.
    if not reference_candidates:

        fuzzy_candidates = []

        for position, row in comparison_data.iterrows():

            other_reference = str(
                row["reference"]
            ).strip().upper()

            if not other_reference:
                continue

            similarity = ratio(
                target_reference,
                other_reference,
            )

            fuzzy_candidates.append(
                (similarity, position, row)
            )

        if not fuzzy_candidates:
            return (
                "No corresponding transaction reference was found.",
                "Check whether the transaction exists in the other source.",
            )

        best_similarity, best_position, best_row = max(
            fuzzy_candidates,
            key=lambda candidate: candidate[0],
        )

        # CASE 2: A sufficiently similar reference exists.
        if best_similarity >= reference_similarity_threshold:

            if best_position in used_positions:
                return (
                    "A similar-reference candidate was already allocated "
                    "to another transaction.",
                    "Review possible duplicate or one-to-many transaction "
                    "allocation.",
                )

            if (
                target_row["transaction_type"]
                != best_row["transaction_type"]
            ):
                return (
                    "Similar reference found, but transaction types differ.",
                    "Confirm whether the transaction is a CREDIT or DEBIT.",
                )

            date_difference = abs(
                (
                    target_row["transaction_date"]
                    - best_row["transaction_date"]
                ).days
            )

            if date_difference > date_tolerance_days:
                return (
                    "Similar reference found, but the date difference "
                    "exceeds the permitted tolerance.",
                    "Check posting dates and confirm the date tolerance.",
                )

            if target_row["amount"] != best_row["amount"]:
                return (
                    "Similar reference found, but transaction amounts differ.",
                    "Investigate deductions, fees or posting adjustments.",
                )

            return (
                "A similar-reference candidate requires manual review.",
                "Review the candidate before approving a match.",
            )

            # CASE 3: Reference exists, but similarity is insufficient.
        return (
            f"Reference similarity is below the required "
            f"{reference_similarity_threshold}% threshold. "
            f"Best similarity: {best_similarity:.2f}%.",
            "Review the reference for possible typing errors.",
        )

    # Exact reference candidates exist.
    same_type_candidates = [
        (position, row)
        for position, row in reference_candidates
        if target_row["transaction_type"] == row["transaction_type"]
    ]

    # CASE 4: Transaction types differ.
    if not same_type_candidates:
        return (
            "Reference exists, but transaction types differ.",
            "Confirm the CREDIT or DEBIT classification.",
        )

    # Calculate date-compatible candidates.
    date_candidates = []

    for position, row in same_type_candidates:

        date_difference = abs(
            (
                target_row["transaction_date"]
                - row["transaction_date"]
            ).days
        )

        if date_difference <= date_tolerance_days:
            date_candidates.append((position, row))

    # CASE 5: Dates exceed the allowed tolerance.
    if not date_candidates:

        minimum_difference = min(
            abs(
                (
                    target_row["transaction_date"]
                    - row["transaction_date"]
                ).days
            )
            for _, row in same_type_candidates
        )

        return (
            f"Reference and transaction type agree, but the closest "
            f"date difference is {minimum_difference} days.",
            "Review posting dates and confirm the permitted tolerance.",
        )

    # CASE 6: Matching candidates were already allocated.
    same_amount_candidates = [
        (position, row)
        for position, row in date_candidates
        if target_row["amount"] == row["amount"]
    ]

    if (
        same_amount_candidates
        and all(
            position in used_positions
            for position, _ in same_amount_candidates
        )
    ):
        return (
            "An otherwise compatible transaction was already allocated "
            "to another record.",
            "Investigate possible duplicate or one-to-many matching.",
        )

    # CASE 7: Reference, type and date align, but amounts differ.
    if not same_amount_candidates:
        return (
            "Reference, transaction type and date are compatible, "
            "but the transaction amounts differ.",
            "Investigate the amount difference, bank charges or adjustments.",
        )

    return (
        "A compatible candidate requires manual reconciliation review.",
        "Review the transaction details before assigning a match.",
    )


def match_transactions(
    bank_data: pd.DataFrame,
    ledger_data: pd.DataFrame,
    date_tolerance_days: int = 3,
    reference_similarity_threshold: int = 90,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Reconcile bank and ledger transactions.

    Matching priority:
        1. Exact reference and amount.
        2. Exact reference with amount mismatch.
        3. Fuzzy reference with exact amount.

    All matching is one-to-one.
    """

    if not isinstance(date_tolerance_days, int) or date_tolerance_days < 0:
        raise ValueError(
            "Date tolerance must be a non-negative integer."
        )

    if (
        not isinstance(reference_similarity_threshold, int)
        or not 0 <= reference_similarity_threshold <= 100
    ):
        raise ValueError(
            "Reference similarity threshold must be between 0 and 100."
        )

   # Validate input columns.
    for name, data in [
        ("Bank", bank_data),
        ("Ledger", ledger_data),
    ]:

        missing = [
            column for column in REQUIRED_COLUMNS
            if column not in data.columns
        ]

        if missing:
            raise ValueError(
                f"{name} data is missing required columns: {missing}"
            )

    # Create independent working copies.
    bank = bank_data.reset_index(drop=True).copy()
    ledger = ledger_data.reset_index(drop=True).copy()

    used_ledger_positions = set()
    paired_bank_positions = set()

    reconciliation_results = []

    used_ledger_positions = set()
    paired_bank_positions = set()

    reconciliation_results = []

    def find_exact_reference_candidate(
        bank_row: pd.Series,
        require_amount_match: bool,
    ):
        """Find the closest unused exact-reference candidate."""

        candidates = []

        for ledger_position, ledger_row in ledger.iterrows():

            if ledger_position in used_ledger_positions:
                continue

            if bank_row["reference"] != ledger_row["reference"]:
                continue

            if (
                bank_row["transaction_type"]
                != ledger_row["transaction_type"]
            ):
                continue

            amounts_equal = (
                bank_row["amount"] == ledger_row["amount"]
            )

            if require_amount_match and not amounts_equal:
                continue

            if not require_amount_match and amounts_equal:
                continue

            date_difference = abs(
                (
                    bank_row["transaction_date"]
                    - ledger_row["transaction_date"]
                ).days
            )

            if date_difference <= date_tolerance_days:
                candidates.append(
                    (date_difference, ledger_position)
                )

        return min(candidates) if candidates else None

    def find_fuzzy_reference_candidate(
        bank_row: pd.Series,
    ):
        """Find a safe candidate with a sufficiently similar reference."""

        candidates = []

        bank_reference = str(
            bank_row["reference"]
        ).strip()

        for ledger_position, ledger_row in ledger.iterrows():

            if ledger_position in used_ledger_positions:
                continue

            ledger_reference = str(
                ledger_row["reference"]
            ).strip()

            if not bank_reference or not ledger_reference:
                continue

            if bank_reference == ledger_reference:
                continue

            if (
                bank_row["transaction_type"]
                != ledger_row["transaction_type"]
            ):
                continue

            if bank_row["amount"] != ledger_row["amount"]:
                continue

            date_difference = abs(
                (
                    bank_row["transaction_date"]
                    - ledger_row["transaction_date"]
                ).days
            )

            if date_difference > date_tolerance_days:
                continue

            similarity = ratio(
                bank_reference,
                ledger_reference,
            )

            if similarity >= reference_similarity_threshold:
                candidates.append(
                    (
                        -similarity,
                        date_difference,
                        ledger_position,
                        similarity,
                    )
                )

        if not candidates:
            return None

        best = min(candidates)

        return best[1], best[2], best[3]

    def record_pair(
        bank_position: int,
        ledger_position: int,
        status: str,
        method: str,
        date_difference: int,
        similarity: float,
    ):
        """Record a reconciliation result."""

        bank_row = bank.loc[bank_position]
        ledger_row = ledger.loc[ledger_position]

        reconciliation_results.append({
            "bank_transaction_id": bank_row["transaction_id"],
            "ledger_entry_id": ledger_row["transaction_id"],
            "bank_reference": bank_row["reference"],
            "ledger_reference": ledger_row["reference"],

            "transaction_type": bank_row["transaction_type"],
            "bank_date": bank_row["transaction_date"],
            "ledger_date": ledger_row["transaction_date"],
            "bank_amount": bank_row["amount"],
            "ledger_amount": ledger_row["amount"],
            "date_difference_days": date_difference,
            "amount_difference": (
                bank_row["amount"] - ledger_row["amount"]
            ),
            "reference_similarity": round(similarity, 2),
            "match_method": method,
            "reconciliation_status": status,
        })

        paired_bank_positions.add(bank_position)
        used_ledger_positions.add(ledger_position)

    # PASS 1: Exact reference and amount matches.
    for bank_position, bank_row in bank.iterrows():

        candidate = find_exact_reference_candidate(
            bank_row,
            require_amount_match=True,
        )

        if candidate is not None:
            date_difference, ledger_position = candidate

            record_pair(
                bank_position,
                ledger_position,
                "MATCHED",
                "EXACT_REFERENCE",
                date_difference,
                100.0,
            )

    # PASS 2: Exact reference but different amounts.
    for bank_position, bank_row in bank.iterrows():

        if bank_position in paired_bank_positions:
            continue

        candidate = find_exact_reference_candidate(
            bank_row,
            require_amount_match=False,
        )

        if candidate is not None:
            date_difference, ledger_position = candidate

            record_pair(
                bank_position,
                ledger_position,
                "AMOUNT_MISMATCH",
                "EXACT_REFERENCE",
                date_difference,
                100.0,
            )

    # PASS 3: Fuzzy reference and exact amount.
    for bank_position, bank_row in bank.iterrows():

        if bank_position in paired_bank_positions:
            continue

        candidate = find_fuzzy_reference_candidate(bank_row)

        if candidate is not None:
            date_difference, ledger_position, similarity = candidate

            record_pair(
                bank_position,
                ledger_position,
                "FUZZY_MATCH",
                "FUZZY_REFERENCE",
                date_difference,
                similarity,
            )

    # Build reconciliation results.
    reconciled_pairs = pd.DataFrame(
        reconciliation_results,
        columns=PAIR_COLUMNS,
    )

    # Identify unmatched bank transactions.
    unmatched_bank = bank.loc[
        ~bank.index.isin(paired_bank_positions)
    ].copy()

    unmatched_bank["reconciliation_status"] = "UNMATCHED"

    bank_diagnostics = [
        diagnose_unmatched(
            bank.loc[position],
            ledger,
            used_ledger_positions,
            date_tolerance_days,
            reference_similarity_threshold,
        )
        for position in unmatched_bank.index
    ]

    unmatched_bank["reconciliation_reason"] = [
        result[0] for result in bank_diagnostics
    ]

    unmatched_bank["recommended_action"] = [
        result[1] for result in bank_diagnostics
    ]

    # Identify unmatched ledger transactions.
    unmatched_ledger = ledger.loc[
        ~ledger.index.isin(used_ledger_positions)
    ].copy()

    unmatched_ledger["reconciliation_status"] = "UNMATCHED"

    ledger_diagnostics = [
        diagnose_unmatched(
            ledger.loc[position],
            bank,
            paired_bank_positions,
            date_tolerance_days,
            reference_similarity_threshold,
        )
        for position in unmatched_ledger.index
    ]

    unmatched_ledger["reconciliation_reason"] = [
        result[0] for result in ledger_diagnostics
    ]

    unmatched_ledger["recommended_action"] = [
        result[1] for result in ledger_diagnostics
    ]

    return reconciled_pairs, unmatched_bank, unmatched_ledger