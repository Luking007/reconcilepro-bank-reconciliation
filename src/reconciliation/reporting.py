from pathlib import Path

import pandas as pd

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment,
    Border,
    Side,
)
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries


def amount_total(data: pd.DataFrame) -> float:
    """Calculate the gross transaction amount."""

    if data.empty or "amount" not in data.columns:
        return 0.0

    amounts = pd.to_numeric(
        data["amount"],
        errors="coerce",
    ).fillna(0)

    return float(amounts.abs().sum())


def signed_transaction_total(data: pd.DataFrame) -> float:
    """
    Calculate net transaction movement.

    CREDIT transactions are positive.
    DEBIT transactions are negative.
    """

    if data.empty:
        return 0.0

    amounts = pd.to_numeric(
        data["amount"],
        errors="coerce",
    ).fillna(0)

    transaction_types = (
        data["transaction_type"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    signed_amounts = amounts.where(
        transaction_types == "CREDIT",
        -amounts,
    )

    return float(signed_amounts.sum())


def style_merged_range(
    worksheet,
    cell_range: str,
    fill_color: str,
    font: Font,
    alignment: Alignment,
):
    """Apply formatting to a merged range."""

    min_col, min_row, max_col, max_row = range_boundaries(
        cell_range
    )

    fill = PatternFill(
        fill_type="solid",
        fgColor=fill_color,
    )

    border_side = Side(
        style="thin",
        color="D9E2F3",
    )

    for row in worksheet.iter_rows(
        min_row=min_row,
        max_row=max_row,
        min_col=min_col,
        max_col=max_col,
    ):
        for cell in row:
            cell.fill = fill
            cell.font = font
            cell.alignment = alignment
            cell.border = Border(
                left=border_side,
                right=border_side,
                top=border_side,
                bottom=border_side,
            )

    worksheet.merge_cells(cell_range)


def create_dashboard(
    workbook: Workbook,
    bank_data: pd.DataFrame,
    ledger_data: pd.DataFrame,
    bank_valid: pd.DataFrame,
    bank_flagged: pd.DataFrame,
    ledger_valid: pd.DataFrame,
    ledger_flagged: pd.DataFrame,
    bank_duplicates: pd.DataFrame,
    ledger_duplicates: pd.DataFrame,
    reconciled_pairs: pd.DataFrame,
    unmatched_bank: pd.DataFrame,
    unmatched_ledger: pd.DataFrame,
):
    """Create the management dashboard worksheet."""

    worksheet = workbook.create_sheet(
        "Dashboard",
        0,
    )

    worksheet.sheet_view.showGridLines = False
    worksheet.freeze_panes = "A4"
    worksheet.sheet_properties.tabColor = "E67E22"

    navy = "0A3D62"
    amber = "E67E22"
    white = "FFFFFF"
    light = "F3F6F9"
    dark = "243746"
    green = "E2F0D9"
    orange = "FCE4D6"

    # Calculate reconciliation categories.
    exact_matches = reconciled_pairs.loc[
        reconciled_pairs["reconciliation_status"] == "MATCHED"
    ]

    fuzzy_matches = reconciled_pairs.loc[
        reconciled_pairs["reconciliation_status"] == "FUZZY_MATCH"
    ]

    amount_mismatches = reconciled_pairs.loc[
        reconciled_pairs["reconciliation_status"] == "AMOUNT_MISMATCH"
    ]

    successful_matches = (
        len(exact_matches) + len(fuzzy_matches)
    )

    total_duplicates = (
        len(bank_duplicates) + len(ledger_duplicates)
    )

    validation_issues = (
        len(bank_flagged) + len(ledger_flagged)
    )

    eligible_bank_records = max(
        len(bank_valid) - len(bank_duplicates),
        0,
    )

    match_coverage = (
        successful_matches / eligible_bank_records
        if eligible_bank_records > 0
        else 0
    )

    open_exceptions = (
        len(amount_mismatches)
        + len(unmatched_bank)
        + len(unmatched_ledger)
        + total_duplicates
        + validation_issues
    )

    # Calculate financial control indicators.
    bank_net = signed_transaction_total(bank_data)
    ledger_net = signed_transaction_total(ledger_data)

    net_difference = bank_net - ledger_net

    mismatch_variance = amount_total(
        amount_mismatches[["amount_difference"]].rename(
            columns={"amount_difference": "amount"}
        )
        if not amount_mismatches.empty
        else pd.DataFrame(columns=["amount"])
    )

    unmatched_bank_value = amount_total(unmatched_bank)
    unmatched_ledger_value = amount_total(unmatched_ledger)

    duplicate_value = (
        amount_total(bank_duplicates)
        + amount_total(ledger_duplicates)
    )

    flagged_value = (
        amount_total(bank_flagged)
        + amount_total(ledger_flagged)
    )

    # Dashboard title.
    style_merged_range(
        worksheet,
        "A1:L2",
        navy,
        Font(
            name="Segoe UI",
            size=20,
            bold=True,
            color=white,
        ),
        Alignment(
            horizontal="center",
            vertical="center",
        ),
    )

    worksheet["A1"] = "BANK RECONCILIATION CONTROL DASHBOARD"

    worksheet.row_dimensions[1].height = 27
    worksheet.row_dimensions[2].height = 18

    style_merged_range(
        worksheet,
        "A3:L3",
        light,
        Font(
            name="Segoe UI",
            size=10,
            italic=True,
            color=dark,
        ),
        Alignment(
            horizontal="center",
            vertical="center",
        ),
    )

    worksheet["A3"] = (
        "Management overview | Reconciliation, exceptions "
        "and financial control indicators"
    )

    # Define KPI cards.
    cards = [
        (
            "A5:C5",
            "A6:C7",
            "CLEAN MATCH COVERAGE",
            match_coverage,
            "0.0%",
            green,
        ),
        (
            "D5:F5",
            "D6:F7",
            "SUCCESSFUL MATCHES",
            successful_matches,
            "0",
            green,
        ),
        (
            "G5:I5",
            "G6:I7",
            "OPEN EXCEPTION ITEMS",
            open_exceptions,
            "0",
            orange,
        ),
        (
            "J5:L5",
            "J6:L7",
            "NET BANK - LEDGER VARIANCE",
            net_difference,
            "#,##0.00;[Red]-#,##0.00",
            light,
        ),
    ]

    for (
        label_range,
        value_range,
        label,
        value,
        number_format,
        value_fill,
    ) in cards:

        style_merged_range(
            worksheet,
            label_range,
            navy,
            Font(
                name="Segoe UI",
                size=10,
                bold=True,
                color=white,
            ),
            Alignment(
                horizontal="center",
                vertical="center",
            ),
        )

        style_merged_range(
            worksheet,
            value_range,
            value_fill,
            Font(
                name="Segoe UI",
                size=21,
                bold=True,
                color=navy,
            ),
            Alignment(
                horizontal="center",
                vertical="center",
            ),
        )

        label_cell = label_range.split(":")[0]
        value_cell = value_range.split(":")[0]

        worksheet[label_cell] = label
        worksheet[value_cell] = value
        worksheet[value_cell].number_format = number_format

    worksheet.row_dimensions[5].height = 24
    worksheet.row_dimensions[6].height = 25
    worksheet.row_dimensions[7].height = 25

    # Reconciliation outcomes section.
    style_merged_range(
        worksheet,
        "A9:L9",
        navy,
        Font(
            name="Segoe UI",
            size=12,
            bold=True,
            color=white,
        ),
        Alignment(
            horizontal="left",
            vertical="center",
        ),
    )

    worksheet["A9"] = "RECONCILIATION OUTCOMES"

    outcome_rows = [
        ["Outcome", "Count"],
        ["Exact matches", len(exact_matches)],
        ["Fuzzy matches", len(fuzzy_matches)],
        ["Amount mismatches", len(amount_mismatches)],
        ["Unmatched bank", len(unmatched_bank)],
        ["Unmatched ledger", len(unmatched_ledger)],
        [
            "Potential duplicates",
            total_duplicates,
        ],
        ["Validation issues", validation_issues],
    ]

    for row_number, values in enumerate(outcome_rows, start=10):

        for column_number, value in enumerate(values, start=1):
            cell = worksheet.cell(
                row=row_number,
                column=column_number,
                value=value,
            )

            cell.font = Font(
                name="Segoe UI",
                size=10,
                bold=(row_number == 10),
                color=white if row_number == 10 else dark,
            )

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor=navy if row_number == 10 else light,
            )

            cell.alignment = Alignment(
                horizontal="left" if column_number == 1 else "center",
                vertical="center",
            )

   # Create reconciliation outcomes chart.
    chart = BarChart()

    # Horizontal bar chart.
    chart.type = "bar"
    chart.style = 10
    chart.title = "Reconciliation Outcome Counts"

    # Keep only the numeric-axis title.
    # Category labels already explain the vertical axis.
    chart.x_axis.title = None
    chart.y_axis.title = "Number of transactions"

    # Improve chart dimensions and spacing.
    chart.height = 5.0
    chart.width = 13.5

    chart.legend = None
    chart.varyColors = True
    chart.gapWidth = 65

    # Start the numeric axis at zero.
    chart.x_axis.scaling.min = 0
    chart.x_axis.majorUnit = 1

    # Read exactly one data series.
    chart_data = Reference(
        worksheet,
        min_col=2,
        min_row=11,
        max_row=17,
    )

    chart_categories = Reference(
        worksheet,
        min_col=1,
        min_row=11,
        max_row=17,
    )

    chart.add_data(
        chart_data,
        titles_from_data=False,
        from_rows=False,
    )

    chart.set_categories(chart_categories)

    # Display numerical values only.
    chart.dataLabels = DataLabelList()
    chart.dataLabels.showVal = True
    chart.dataLabels.showCatName = False
    chart.dataLabels.showSerName = False
    chart.dataLabels.showLegendKey = False
    chart.dataLabels.dLblPos = "outEnd"

    worksheet.add_chart(
        chart,
        "D10",
    )

    # Financial control indicators.
    style_merged_range(
        worksheet,
        "A21:L21",
        navy,
        Font(
            name="Segoe UI",
            size=12,
            bold=True,
            color=white,
        ),
        Alignment(
            horizontal="left",
            vertical="center",
        ),
    )

    worksheet["A21"] = "FINANCIAL CONTROL INDICATORS"

    financial_rows = [
        ["Indicator", "Amount (source currency)"],
        ["Bank net movement", bank_net],
        ["Ledger net movement", ledger_net],
        ["Net movement variance (Bank - Ledger)", net_difference],
        ["Amount mismatch variance", mismatch_variance],
        ["Gross unmatched bank amount", unmatched_bank_value],
        ["Gross unmatched ledger amount", unmatched_ledger_value],
        ["Gross potential duplicate amount", duplicate_value],
        ["Gross flagged transaction amount", flagged_value],
    ]

    for row_number, values in enumerate(financial_rows, start=22):

        for column_number, value in enumerate(values, start=1):

            cell = worksheet.cell(
                row=row_number,
                column=column_number,
                value=value,
            )

            cell.font = Font(
                name="Segoe UI",
                size=10,
                bold=(row_number == 22),
                color=white if row_number == 22 else dark,
            )

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor=navy if row_number == 22 else light,
            )

            cell.alignment = Alignment(
                horizontal="left" if column_number == 1 else "right",
                vertical="center",
            )

            if column_number == 2 and row_number > 22:
                cell.number_format = (
                    '#,##0.00;[Red]-#,##0.00'
                )

                # Explain the KPI calculations.
    style_merged_range(
        worksheet,
        "A33:L33",
        amber,
        Font(
            name="Segoe UI",
            size=11,
            bold=True,
            color=white,
        ),
        Alignment(
            horizontal="left",
            vertical="center",
        ),
    )

    worksheet["A33"] = "DASHBOARD DEFINITIONS AND CONTROL NOTES"

    notes = [
        (
            "Match coverage = exact and fuzzy matches divided by valid "
            "bank transactions after duplicate screening."
        ),
        (
            "Successful matches include both exact and fuzzy matches. "
            "Fuzzy matches remain separately identifiable."
        ),
        (
            "Net movement treats CREDIT as positive and DEBIT as negative."
        ),
        (
            "Gross exception amounts are review indicators, not confirmed "
            "financial losses. Do not add them together as a loss estimate."
        ),
        (
            "Fuzzy matches and all flagged exceptions remain subject to "
            "appropriate finance-team review."
        ),
    ]

    for row_number, note in enumerate(notes, start=34):

        worksheet.merge_cells(
            start_row=row_number,
            start_column=1,
            end_row=row_number,
            end_column=12,
        )

        cell = worksheet.cell(
            row=row_number,
            column=1,
            value=note,
        )

        cell.font = Font(
            name="Segoe UI",
            size=9,
            color=dark,
        )

        cell.alignment = Alignment(
            horizontal="left",
            vertical="center",
            wrap_text=True,
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor=light,
        )

        worksheet.row_dimensions[row_number].height = 25

    # Set practical worksheet widths.
    worksheet.column_dimensions["A"].width = 38
    worksheet.column_dimensions["B"].width = 23

    for column in ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L"]:
        worksheet.column_dimensions[column].width = 13


def export_reconciliation_report(
    output_path: str | Path,
    bank_data: pd.DataFrame,
    ledger_data: pd.DataFrame,
    bank_valid: pd.DataFrame,
    bank_flagged: pd.DataFrame,
    ledger_valid: pd.DataFrame,
    ledger_flagged: pd.DataFrame,
    bank_duplicates: pd.DataFrame,
    ledger_duplicates: pd.DataFrame,
    reconciled_pairs: pd.DataFrame,
    unmatched_bank: pd.DataFrame,
    unmatched_ledger: pd.DataFrame,
) -> Path:
    """Export reconciliation results into a formatted Excel workbook."""

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Separate reconciliation outcomes.
    exact_matches = reconciled_pairs.loc[
        reconciled_pairs["reconciliation_status"] == "MATCHED"
    ].copy()

    fuzzy_matches = reconciled_pairs.loc[
        reconciled_pairs["reconciliation_status"] == "FUZZY_MATCH"
    ].copy()

    amount_mismatches = reconciled_pairs.loc[
        reconciled_pairs["reconciliation_status"] == "AMOUNT_MISMATCH"
    ].copy()

    # Combine potential duplicates.
    potential_duplicates = pd.concat(
        [bank_duplicates, ledger_duplicates],
        ignore_index=True,
    )

    # Combine validation issues.
    validation_issues = pd.concat(
        [bank_flagged, ledger_flagged],
        ignore_index=True,
    )

    # Calculate financial totals using transaction types.
    bank_total = signed_transaction_total(bank_data)
    ledger_total = signed_transaction_total(ledger_data)

    total_successful_matches = (
        len(exact_matches) + len(fuzzy_matches)
    )

    total_duplicates = (
        len(bank_duplicates) + len(ledger_duplicates)
    )

    summary = pd.DataFrame([
        ["Bank transactions imported", len(bank_data)],
        ["Ledger transactions imported", len(ledger_data)],
        ["Valid bank transactions", len(bank_valid)],
        ["Valid ledger transactions", len(ledger_valid)],
        ["Flagged bank transactions", len(bank_flagged)],
        ["Flagged ledger transactions", len(ledger_flagged)],
        ["Potential duplicate bank transactions", len(bank_duplicates)],
        ["Potential duplicate ledger transactions", len(ledger_duplicates)],
        ["Total potential duplicates", total_duplicates],
        ["Bank transactions eligible for matching", len(bank_valid) - len(bank_duplicates)],
        ["Ledger transactions eligible for matching", len(ledger_valid) - len(ledger_duplicates)],
        ["Exact matches", len(exact_matches)],
        ["Fuzzy matches", len(fuzzy_matches)],
        ["Total successful matches", total_successful_matches],
        ["Amount mismatches", len(amount_mismatches)],
        ["Unmatched bank transactions", len(unmatched_bank)],
        ["Unmatched ledger transactions", len(unmatched_ledger)],
        ["Bank net movement", bank_total],
        ["Ledger net movement", ledger_total],
        ["Net value difference (Bank - Ledger)", bank_total - ledger_total],
    ], columns=["Metric", "Value"])

    # Define report worksheets.
    report_sheets = {
        "Summary": summary,
        "Matched": exact_matches,
        "Fuzzy_Matches": fuzzy_matches,
        "Amount_Mismatches": amount_mismatches,
        "Unmatched_Bank": unmatched_bank,
        "Unmatched_Ledger": unmatched_ledger,
        "Potential_Duplicates": potential_duplicates,
        "Validation_Issues": validation_issues,
    }

    # Generate the Excel workbook.
    with pd.ExcelWriter(
        output_file,
        engine="openpyxl",
    ) as writer:

        for sheet_name, dataframe in report_sheets.items():

            dataframe.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False,
            )

        workbook = writer.book

        header_fill = PatternFill(
            fill_type="solid",
            fgColor="0A3D62",
        )

        header_font = Font(
            bold=True,
            color="FFFFFF",
        )

        for worksheet in workbook.worksheets:

            worksheet.freeze_panes = "A2"

            if worksheet.max_row >= 2:
                worksheet.auto_filter.ref = worksheet.dimensions

            for cell in worksheet[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                )

            for column_cells in worksheet.columns:

                column_letter = get_column_letter(
                    column_cells[0].column
                )

                maximum_length = max(
                    len(str(cell.value or ""))
                    for cell in column_cells
                )

                worksheet.column_dimensions[column_letter].width = min(
                    maximum_length + 3,
                    40,
                )

            for column_cells in worksheet.columns:

                heading = str(
                    column_cells[0].value or ""
                ).lower()

                if "amount" in heading or "movement" in heading or "variance" in heading:
                    for cell in column_cells[1:]:
                        if isinstance(cell.value, (int, float)):
                            cell.number_format = (
                                '#,##0.00;[Red]-#,##0.00'
                            )

                if heading == "reference_similarity":
                    for cell in column_cells[1:]:
                        cell.number_format = '0.00"%"'

            worksheet.sheet_view.showGridLines = False

    # Create the dashboard using the same reconciliation results.
    from openpyxl import load_workbook

    workbook = load_workbook(output_file)

    create_dashboard(
        workbook=workbook,
        bank_data=bank_data,
        ledger_data=ledger_data,
        bank_valid=bank_valid,
        bank_flagged=bank_flagged,
        ledger_valid=ledger_valid,
        ledger_flagged=ledger_flagged,
        bank_duplicates=bank_duplicates,
        ledger_duplicates=ledger_duplicates,
        reconciled_pairs=reconciled_pairs,
        unmatched_bank=unmatched_bank,
        unmatched_ledger=unmatched_ledger,
    )

    workbook.save(output_file)

    return output_file