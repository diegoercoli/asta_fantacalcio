"""Rebuild data/dataframe/quotazioni.parquet from the current-season raw Excel export.

Picks the most recent Quotazioni_Fantacalcio_Stagione_YYYY_YY.xlsx under data/raw/
(sheet "Tutti", header=1 because the first row is a banner).
"""
import glob
import os
import re
from pathlib import Path

import pandas as pd


def __extract_season(filename: str) -> str:
    # "Quotazioni_Fantacalcio_Stagione_2026_27.xlsx" -> "2026_27"
    match = re.search(r"Stagione_(\d{4}_\d{2})", filename)
    return match.group(1) if match else filename


def find_latest_quotazioni_file(path_raw_files: str) -> str:
    """Return the path of the most recent season's quotations export."""
    excel_pattern = os.path.join(path_raw_files, "Quotazioni_Fantacalcio_Stagione_*.xlsx")
    excel_files = glob.glob(excel_pattern)

    if not excel_files:
        raise FileNotFoundError(f"No quotations Excel file found in {path_raw_files}")

    latest = max(excel_files, key=lambda f: __extract_season(os.path.basename(f)))
    print(f"Found quotations files: {[os.path.basename(f) for f in excel_files]}")
    print(f"   └── Using latest: {os.path.basename(latest)}")
    return latest


def generate_quotazioni_dataframe(path_raw_files: str) -> pd.DataFrame:
    file_path = find_latest_quotazioni_file(path_raw_files)
    df = pd.read_excel(file_path, sheet_name="Tutti", header=1)

    print(f"✓ Read {df.shape[0]} rows, {df.shape[1]} columns")

    expected_columns = {"Id", "R", "Nome", "Squadra", "Qt.I", "Qt.A"}
    missing = expected_columns - set(df.columns)
    if missing:
        raise AssertionError(f"Missing expected columns in {os.path.basename(file_path)}: {missing}")

    duplicated = df["Id"].duplicated().sum()
    if duplicated:
        raise AssertionError(f"Found {duplicated} duplicated player Ids in {os.path.basename(file_path)}")

    return df


def main():
    base_path = Path(__file__).resolve().parents[2]
    df_quotazioni = generate_quotazioni_dataframe(str(base_path / "data/raw"))

    output_path = base_path / "data/dataframe/quotazioni.parquet"
    df_quotazioni.to_parquet(output_path, engine="pyarrow", index=False)
    print(f"\n✓ Written {len(df_quotazioni)} rows to {output_path}")


if __name__ == "__main__":
    main()
