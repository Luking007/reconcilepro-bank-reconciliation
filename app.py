from datetime import date
from io import BytesIO
from pathlib import Path
import hashlib
import re
import tempfile

import pandas as pd
import streamlit as st

from src.reconciliation.cleaners import (
    standardize_uploaded_transactions,
)
from src.reconciliation.validators import validate_transactions
from src.reconciliation.duplicates import detect_duplicates
from src.reconciliation.matcher import match_transactions
from src.reconciliation.reporting import export_reconciliation_report
from src.reconciliation.reporting import signed_transaction_total


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="ReconcilePro",
    page_icon="📊",
    layout="wide",
)

FIELD_LABELS = {
    "transaction_id": "Transaction ID",
    "transaction_date": "Transaction Date",
    "description": "Description / Narration",
    "reference": "Transaction Reference",
    "amount": "Transaction Amount",
    "transaction_type": "Transaction Type (Credit / Debit)",
}

FIELD_ALIASES = {
    "transaction_id": [
        "bank_transaction_id",
        "ledger_entry_id",
        "transaction_id",
        "transaction no",
        "transaction number",
        "journal no",
        "journal number",
        "entry id",
        "id",
    ],
    "transaction_date": [
        "transaction_date",
        "posting_date",
        "value date",
        "transaction date",
        "posting date",
        "booking date",
        "effective date",
        "date",
    ],
    "description": [
        "narration",
        "particulars",
        "description",
        "details",
        "memo",
        "narrative",
        "transaction details",
    ],
    "reference": [
        "reference",
        "reference no",
        "ref",
        "ref no",
        "ref number",
        "invoice ref",
        "invoice reference",
        "transaction reference",
        "payment reference",
        "external reference",
    ],
    "amount": [
        "amount",
        "transaction amount",
        "transaction value",
        "value",
        "net amount",
    ],
    "transaction_type": [
        "transaction_type",
        "transaction type",
        "type",
        "dr cr",
        "dr/cr",
        "debit credit",
        "dr cr indicator",
        "transaction indicator",
        "entry type",
        "credit debit indicator",
    ],
}


# ---------------------------------------------------------
# FILE HANDLING
# ---------------------------------------------------------

def read_uploaded_file(uploaded_file):
    """Read an uploaded CSV or Excel file."""

    extension = Path(uploaded_file.name).suffix.lower()

    content = uploaded_file.getvalue()

    if extension == ".csv":
        data = pd.read_csv(BytesIO(content))

    elif extension == ".xlsx":
        data = pd.read_excel(
            BytesIO(content),
            engine="openpyxl",
        )

    else:
        raise ValueError(
            "Please upload a CSV or XLSX file."
        )

    if data.empty:
        raise ValueError(
            f"{uploaded_file.name} contains no transaction records."
        )

    if len(data.columns) != len(set(data.columns)):
        raise ValueError(
            f"{uploaded_file.name} contains duplicate column headings. "
            "Rename the duplicate headings before uploading."
        )

    return data


def normalize_heading(value):
    """Normalize column headings for comparison."""

    return re.sub(
        r"[^a-z0-9]+",
        "",
        str(value).lower(),
    )


def suggest_column_mapping(source_columns):
    """Suggest a source column for each standard transaction field."""

    suggestions = {}

    normalized_columns = {
        normalize_heading(column): column
        for column in source_columns
    }

    used_columns = set()

    for field, aliases in FIELD_ALIASES.items():

        selected = None

        for alias in aliases:

            normalized_alias = normalize_heading(alias)

            candidate = normalized_columns.get(
                normalized_alias
            )

            if candidate is not None and candidate not in used_columns:
                selected = candidate
                break

        suggestions[field] = selected

        if selected is not None:
            used_columns.add(selected)

    return suggestions


def render_column_mapping(
    dataframe,
    source,
    file_hash,
):
    """Display interactive column-mapping dropdowns."""

    suggestions = suggest_column_mapping(
        dataframe.columns
    )

    selected_mapping = {}

    st.markdown(
        f"{source.title()} column assignments"
    )

    st.caption(
        "Review the suggested columns. You can change any selection "
        "using the dropdowns."
    )

    columns_layout = st.columns(2)

    source_prefix = source.lower()

    for index, field in enumerate(FIELD_LABELS):

        options = [
            "— Select a column —",
            *[str(column) for column in dataframe.columns],
        ]

        suggestion = suggestions[field]

        default_index = (
            options.index(str(suggestion))
            if suggestion is not None
            else 0
        )

        with columns_layout[index % 2]:

            selection = st.selectbox(
                FIELD_LABELS[field],
                options=options,
                index=default_index,
                key=(
                    f"{source_prefix}_{file_hash[:10]}_{field}"
                ),
            )

        selected_mapping[field] = (
            ""
            if selection == "— Select a column —"
            else selection
        )

    return selected_mapping


def mapping_is_valid(mapping):
    """Check that all required columns have distinct assignments."""

    selected = list(mapping.values())

    all_selected = all(selected)

    all_distinct = (
        len(selected) == len(set(selected))
    )

    return all_selected and all_distinct


# ---------------------------------------------------------
# FILE SIGNATURE
# ---------------------------------------------------------

def calculate_file_signature(
    bank_file,
    ledger_file,
    date_tolerance,
    similarity_threshold,
    bank_mapping,
    ledger_mapping,
):
    """Identify files and settings used in a reconciliation run."""

    bank_hash = hashlib.sha256(
        bank_file.getvalue()
    ).hexdigest()

    ledger_hash = hashlib.sha256(
        ledger_file.getvalue()
    ).hexdigest()

    return (
        bank_hash,
        ledger_hash,
        date_tolerance,
        similarity_threshold,
        tuple(sorted(bank_mapping.items())),
        tuple(sorted(ledger_mapping.items())),
    )


# ---------------------------------------------------------
# RECONCILIATION ENGINE
# ---------------------------------------------------------

def process_reconciliation(
    bank_raw,
    ledger_raw,
    bank_mapping,
    ledger_mapping,
    date_tolerance,
    similarity_threshold,
):
    """Execute the complete reconciliation workflow."""

    # 1. Standardize uploaded bank and ledger data.
    bank = standardize_uploaded_transactions(
        bank_raw,
        bank_mapping,
        "BANK",
    )

    ledger = standardize_uploaded_transactions(
        ledger_raw,
        ledger_mapping,
        "LEDGER",
    )

    # 2. Validate transactions.
    bank_valid, bank_flagged = validate_transactions(bank)
    ledger_valid, ledger_flagged = validate_transactions(ledger)

    # 3. Detect potential duplicates.
    bank_unique, bank_duplicates = detect_duplicates(bank_valid)
    ledger_unique, ledger_duplicates = detect_duplicates(ledger_valid)

    # 4. Reconcile eligible transactions.
    pairs, unmatched_bank, unmatched_ledger = match_transactions(
        bank_unique,
        ledger_unique,
        date_tolerance_days=date_tolerance,
        reference_similarity_threshold=similarity_threshold,
    )

    # 5. Calculate operational indicators.
    exact_matches = int(
        (pairs["reconciliation_status"] == "MATCHED").sum()
    )

    fuzzy_matches = int(
        (pairs["reconciliation_status"] == "FUZZY_MATCH").sum()
    )

    amount_mismatches = int(
        (pairs["reconciliation_status"] == "AMOUNT_MISMATCH").sum()
    )

    successful_matches = exact_matches + fuzzy_matches

    total_duplicates = (
        len(bank_duplicates) + len(ledger_duplicates)
    )

    match_coverage = (
        successful_matches / len(bank_unique)
        if len(bank_unique) > 0
        else 0
    )

    net_difference = (
        signed_transaction_total(bank)
        - signed_transaction_total(ledger)
    )

    # 6. Generate the Excel report.
    with tempfile.TemporaryDirectory() as temp_directory:

        report_path = (
            Path(temp_directory)
            / "reconciliation_report.xlsx"
        )

        export_reconciliation_report(
            output_path=report_path,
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

        report_bytes = report_path.read_bytes()

    return {
        "bank": bank,
        "ledger": ledger,
        "bank_valid": bank_valid,
        "bank_flagged": bank_flagged,
        "ledger_valid": ledger_valid,
        "ledger_flagged": ledger_flagged,
        "bank_duplicates": bank_duplicates,
        "ledger_duplicates": ledger_duplicates,
        "pairs": pairs,
        "unmatched_bank": unmatched_bank,
        "unmatched_ledger": unmatched_ledger,
        "exact_matches": exact_matches,
        "fuzzy_matches": fuzzy_matches,
        "amount_mismatches": amount_mismatches,
        "successful_matches": successful_matches,
        "total_duplicates": total_duplicates,
        "match_coverage": match_coverage,
        "net_difference": net_difference,
        "report_bytes": report_bytes,
    }


# ---------------------------------------------------------
# APPLICATION HEADER
# ---------------------------------------------------------

st.title("📊 ReconcilePro")

st.caption(
    "Automated Bank & Ledger Reconciliation System"
)

st.markdown(
    """
    Upload your bank statement and accounting ledger.
    Map their columns, reconcile transactions, investigate exceptions
    and generate a professional management report.
    """
)

st.divider()


# ---------------------------------------------------------
# RECONCILIATION SETTINGS
# ---------------------------------------------------------

st.sidebar.title("Reconciliation Settings")

date_tolerance = st.sidebar.slider(
    "Date tolerance (days)",
    min_value=0,
    max_value=10,
    value=3,
)

similarity_threshold = st.sidebar.slider(
    "Reference similarity threshold (%)",
    min_value=70,
    max_value=100,
    value=90,
)

st.sidebar.divider()

st.sidebar.caption(
    "Fuzzy matches are reported separately. Potential duplicates "
    "and exceptions require finance-team review."
)


# ---------------------------------------------------------
# FILE UPLOADS
# ---------------------------------------------------------

st.subheader("1. Upload transaction files")

bank_column, ledger_column = st.columns(2)

with bank_column:
    bank_file = st.file_uploader(
        "Bank statement",
        type=["csv", "xlsx"],
        key="bank_upload",
    )

with ledger_column:
    ledger_file = st.file_uploader(
        "Accounting ledger",
        type=["csv", "xlsx"],
        key="ledger_upload",
    )


bank_raw = None
ledger_raw = None
bank_mapping = {}
ledger_mapping = {}

bank_file_hash = ""
ledger_file_hash = ""

upload_error = None


# ---------------------------------------------------------
# READ UPLOADED FILES
# ---------------------------------------------------------

if bank_file is not None:

    try:
        bank_raw = read_uploaded_file(bank_file)

        bank_file_hash = hashlib.sha256(
            bank_file.getvalue()
        ).hexdigest()

        st.success(
            f"Bank statement loaded: {bank_file.name} "
            f"({len(bank_raw)} records)"
        )

    except Exception as error:
        upload_error = str(error)
        st.error(f"Bank file error: {error}")


if ledger_file is not None:

    try:
        ledger_raw = read_uploaded_file(ledger_file)

        ledger_file_hash = hashlib.sha256(
            ledger_file.getvalue()
        ).hexdigest()

        st.success(
            f"Accounting ledger loaded: {ledger_file.name} "
            f"({len(ledger_raw)} records)"
        )

    except Exception as error:
        upload_error = str(error)
        st.error(f"Ledger file error: {error}")


# ---------------------------------------------------------
# COLUMN MAPPING INTERFACE
# ---------------------------------------------------------

if bank_raw is not None and ledger_raw is not None and upload_error is None:

    st.divider()

    st.subheader("2. Map your transaction columns")

    st.caption(
        "ReconcilePro automatically suggests matching column names. "
        "Review both mappings before proceeding."
    )

    bank_expander, ledger_expander = st.columns(2)

    with bank_expander:
        with st.expander("Bank statement mapping", expanded=True):

            st.caption("Original bank statement columns")

            st.dataframe(
                bank_raw.head(5),
                width="stretch",
                hide_index=True,
            )

            bank_mapping = render_column_mapping(
                bank_raw,
                "BANK",
                bank_file_hash,
            )

    with ledger_expander:
        with st.expander("Accounting ledger mapping", expanded=True):

            st.caption("Original ledger columns")

            st.dataframe(
                ledger_raw.head(5),
                width="stretch",
                hide_index=True,
            )

            ledger_mapping = render_column_mapping(
                ledger_raw,
                "LEDGER",
                ledger_file_hash,
            )

    # Validate the selections.
    bank_mapping_valid = mapping_is_valid(bank_mapping)
    ledger_mapping_valid = mapping_is_valid(ledger_mapping)

    if not bank_mapping_valid:
        st.warning(
            "Bank mapping is incomplete or uses the same source column "
            "more than once. Please review your selections."
        )

    if not ledger_mapping_valid:
        st.warning(
            "Ledger mapping is incomplete or uses the same source column "
            "more than once. Please review your selections."
        )

    # -----------------------------------------------------
    # RUN RECONCILIATION
    # -----------------------------------------------------

    st.divider()

    st.subheader("3. Process transactions")

    run_button = st.button(
        "▶️ Run Reconciliation",
        type="primary",
        width="stretch",
        disabled=not (
            bank_mapping_valid and ledger_mapping_valid
        ),
    )

    if run_button:

        st.session_state.pop(
            "reconciliation_result",
            None,
        )

        st.session_state.pop(
            "reconciliation_signature",
            None,
        )

        try:
            with st.spinner(
                "Standardizing transactions, detecting duplicates "
                "and generating your management report..."
            ):

                result = process_reconciliation(
                    bank_raw,
                    ledger_raw,
                    bank_mapping,
                    ledger_mapping,
                    date_tolerance,
                    similarity_threshold,
                )

                signature = calculate_file_signature(
                    bank_file,
                    ledger_file,
                    date_tolerance,
                    similarity_threshold,
                    bank_mapping,
                    ledger_mapping,
                )

                st.session_state["reconciliation_result"] = result
                st.session_state["reconciliation_signature"] = signature

            st.success("Reconciliation completed successfully!")

        except Exception as error:
            st.error(
                f"Reconciliation could not be completed: {error}"
            )


# ---------------------------------------------------------
# DISPLAY RECONCILIATION RESULTS
# ---------------------------------------------------------

if (
    bank_file is not None
    and ledger_file is not None
    and bank_raw is not None
    and ledger_raw is not None
    and bank_mapping
    and ledger_mapping
):

    result = st.session_state.get(
        "reconciliation_result"
    )

    stored_signature = st.session_state.get(
        "reconciliation_signature"
    )

    current_signature = calculate_file_signature(
        bank_file,
        ledger_file,
        date_tolerance,
        similarity_threshold,
        bank_mapping,
        ledger_mapping,
    )

    if result is not None and stored_signature == current_signature:

        st.divider()

        st.subheader("4. Reconciliation results")

        # Main KPI cards.
        metric_columns = st.columns(4)

        metric_columns[0].metric(
            "Exact matches",
            result["exact_matches"],
        )

        metric_columns[1].metric(
            "Fuzzy matches",
            result["fuzzy_matches"],
        )

        metric_columns[2].metric(
            "Amount mismatches",
            result["amount_mismatches"],
        )

        metric_columns[3].metric(
            "Potential duplicates",
            result["total_duplicates"],
        )

        secondary_metrics = st.columns(3)

        secondary_metrics[0].metric(
            "Match coverage",
            f"{result['match_coverage']:.1%}",
        )

        secondary_metrics[1].metric(
            "Unmatched bank",
            len(result["unmatched_bank"]),
        )

        secondary_metrics[2].metric(
            "Unmatched ledger",
            len(result["unmatched_ledger"]),
        )

        st.metric(
            "Net bank-ledger variance",
            f"{result['net_difference']:,.2f}",
        )

        # Transaction overview.
        st.subheader("Transaction overview")

        overview = pd.DataFrame({
            "Category": [
                "Bank transactions",
                "Ledger transactions",
                "Valid bank records",
                "Flagged bank records",
                "Valid ledger records",
                "Flagged ledger records",
            ],
            "Count": [
                len(result["bank"]),
                len(result["ledger"]),
                len(result["bank_valid"]),
                len(result["bank_flagged"]),
                len(result["ledger_valid"]),
                len(result["ledger_flagged"]),
            ],
        })

        st.dataframe(
            overview,
            width="stretch",
            hide_index=True,
        )
# Unmatched bank transactions.
        with st.expander("Review unmatched bank transactions"):

            unmatched_bank = result["unmatched_bank"]

            if unmatched_bank.empty:
                st.success("No unmatched bank transactions.")
            else:
                st.dataframe(
                    unmatched_bank,
                    width="stretch",
                    hide_index=True,
                )

        # Unmatched ledger transactions.
        with st.expander("Review unmatched ledger transactions"):

            unmatched_ledger = result["unmatched_ledger"]

            if unmatched_ledger.empty:
                st.success("No unmatched ledger transactions.")
            else:
                st.dataframe(
                    unmatched_ledger,
                    width="stretch",
                    hide_index=True,
                )

        # Potential duplicate transactions.
        with st.expander("Review potential duplicates"):

            bank_duplicates = result["bank_duplicates"]
            ledger_duplicates = result["ledger_duplicates"]

            if bank_duplicates.empty and ledger_duplicates.empty:
                st.success("No potential duplicates found.")
            else:
                st.write("Bank statement duplicates")
                st.dataframe(
                    bank_duplicates,
                    width="stretch",
                    hide_index=True,
                )

                st.write("Accounting ledger duplicates")
                st.dataframe(
                    ledger_duplicates,
                    width="stretch",
                    hide_index=True,
                )

        # Validation issues.
        with st.expander("Review validation issues"):

            bank_flagged = result["bank_flagged"]
            ledger_flagged = result["ledger_flagged"]

            if bank_flagged.empty and ledger_flagged.empty:
                st.success("No validation issues found.")
            else:
                st.write("Flagged bank records")
                st.dataframe(
                    bank_flagged,
                    width="stretch",
                    hide_index=True,
                )

                st.write("Flagged ledger records")
                st.dataframe(
                    ledger_flagged,
                    width="stretch",
                    hide_index=True,
                )

        # Reconciled transactions.
        with st.expander("View reconciled transactions"):

            st.dataframe(
                result["pairs"],
                width="stretch",
                hide_index=True,
            )

        # Amount mismatches.
        with st.expander("Review amount mismatches"):

            mismatches = result["pairs"].loc[
                result["pairs"]["reconciliation_status"]
                == "AMOUNT_MISMATCH"
            ]

            if mismatches.empty:
                st.info("No amount mismatches found.")
            else:
                st.dataframe(
                    mismatches,
                    width="stretch",
                    hide_index=True,
                )

                # -------------------------------------------------
        # DOWNLOAD RECONCILIATION REPORT
        # -------------------------------------------------

        st.divider()

        st.subheader(
            "5. Download your Excel reconciliation report"
        )

        st.caption(
            "Your reconciliation report is ready. "
            "Download the Excel workbook for further review."
        )

        st.download_button(
            label="⬇️ Download Excel Reconciliation Report",
            data=result["report_bytes"],
            file_name=(
                f"ReconcilePro_Reconciliation_Report_"
                f"{date.today().isoformat()}.xlsx"
            ),
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            key="download_reconciliation_report",
        )