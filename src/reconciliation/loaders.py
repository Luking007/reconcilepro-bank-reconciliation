from pathlib import Path

import pandas as pd


def load_tabular_file(file_path: str | Path) -> pd.DataFrame:
    """
    Load transaction data from a supported CSV or Excel file.

    Parameters:
        file_path: Location of the input file.

    Returns:
        A pandas DataFrame containing the imported records.

    Raises:
        FileNotFoundError: If the specified file does not exist.
        ValueError: If the file format is unsupported or the file is empty.
    """

    # Convert the supplied file path into a Path object.
    path = Path(file_path)

    # Confirm that the file exists.
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    # Confirm that the path points to a file.
    if not path.is_file():
        raise ValueError(f"The supplied path is not a file: {path}")

    # Identify the file extension.
    extension = path.suffix.lower()

    # Import CSV files.
    if extension == ".csv":
        try:
            data = pd.read_csv(path)
        except pd.errors.EmptyDataError as exc:
            raise ValueError("The CSV file contains no data.") from exc

    # Import Excel files.
    elif extension == ".xlsx":
        data = pd.read_excel(path, engine="openpyxl")

    # Reject unsupported file formats.
    else:
        raise ValueError(
            f"Unsupported file format: {extension}. "
            "Please provide a CSV or XLSX file."
        )

    # Check whether the imported file contains records.
    if data.empty:
        raise ValueError(f"The file contains no transaction records: {path}")

    return data