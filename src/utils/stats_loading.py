import glob
import os
from pathlib import Path
from typing import Dict

import pandas as pd


def __validate_fantacalcio_data(df_stats: Dict[str, Dict[str, pd.DataFrame]]) -> bool:
    """
    Validate that for each season file:
    1. Total rows in 'Tutti' equals sum of rows in position-specific sheets
    2. All sheets have the same number of columns
    3. All seasons have the same structure

    Args:
        df_stats: Dictionary with season files as keys, containing position DataFrames

    Returns:
        bool: True if validation passes

    Raises:
        AssertionError: If validation fails with detailed error message
    """

    print("🔍 VALIDATING FANTACALCIO DATA STRUCTURE")
    print("=" * 50)

    expected_sheets = {'Tutti', 'Portieri', 'Difensori', 'Centrocampisti', 'Attaccanti'}
    position_sheets = {'Portieri', 'Difensori', 'Centrocampisti', 'Attaccanti'}

    validation_results = []

    for season_file, sheets in df_stats.items():
        print(f"\n📊 Validating: {season_file}")

        # Check if all expected sheets are present
        actual_sheets = set(sheets.keys())
        if actual_sheets != expected_sheets:
            missing = expected_sheets - actual_sheets
            extra = actual_sheets - expected_sheets
            error_msg = f"Sheet mismatch in {season_file}:"
            if missing:
                error_msg += f" Missing: {missing}"
            if extra:
                error_msg += f" Extra: {extra}"
            raise AssertionError(error_msg)

        # Get DataFrames
        tutti_df = sheets['Tutti']
        position_dfs = {pos: sheets[pos] for pos in position_sheets}

        # Validation 1: Check column consistency
        tutti_cols = tutti_df.shape[1]
        print(f"   ├── Tutti columns: {tutti_cols}")

        for pos_name, pos_df in position_dfs.items():
            pos_cols = pos_df.shape[1]
            print(f"   ├── {pos_name} columns: {pos_cols}")

            if pos_cols != tutti_cols:
                raise AssertionError(
                    f"Column mismatch in {season_file}: "
                    f"Tutti has {tutti_cols} columns, {pos_name} has {pos_cols} columns"
                )

        # Validation 2: Check row sum consistency
        tutti_rows = tutti_df.shape[0]
        position_row_sum = sum(df.shape[0] for df in position_dfs.values())

        print(f"   ├── Tutti rows: {tutti_rows}")
        print(f"   ├── Position rows sum: {position_row_sum}")

        for pos_name, pos_df in position_dfs.items():
            print(f"   │    ├── {pos_name}: {pos_df.shape[0]} rows")

        if tutti_rows != position_row_sum:
            print(f"\n❌ ROW COUNT MISMATCH DETECTED in {season_file}")
            print(f"   Tutti: {tutti_rows} rows, Position sum: {position_row_sum} rows")

            raise AssertionError(
                f"Row count mismatch in {season_file}: "
                f"Tutti has {tutti_rows} rows, but position sheets sum to {position_row_sum} rows. "
                f"See detailed analysis above."
            )

        print(f"   └── ✅ {season_file} validation passed")

        validation_results.append({
            'season': season_file,
            'total_players': tutti_rows,
            'columns': tutti_cols,
            'portieri': position_dfs['Portieri'].shape[0],
            'difensori': position_dfs['Difensori'].shape[0],
            'centrocampisti': position_dfs['Centrocampisti'].shape[0],
            'attaccanti': position_dfs['Attaccanti'].shape[0]
        })

    # Cross-season validation: Check column consistency across seasons
    print(f"\n🔄 CROSS-SEASON VALIDATION")
    print("-" * 30)

    column_counts = [result['columns'] for result in validation_results]
    if len(set(column_counts)) > 1:
        raise AssertionError(
            f"Column count inconsistency across seasons: {dict(zip([r['season'] for r in validation_results], column_counts))}"
        )

    print(f"✅ All {len(df_stats)} seasons have consistent structure:")
    print(f"   • {column_counts[0]} columns per sheet")
    print(f"   • Row sums match between 'Tutti' and position sheets")

    return True


def __combine_fantacalcio_data(df_stats: Dict[str, Dict[str, pd.DataFrame]],
                           validate_first: bool = True) -> pd.DataFrame:
    """
        Combine all seasons of Fantacalcio data from 'Tutti' sheets only

        Args:
            df_stats: Dictionary with season files as keys, containing position DataFrames
            validate_first: Whether to validate data structure before combining

        Returns:
            pd.DataFrame: Combined DataFrame with all players from all seasons
        """

    if validate_first:
        __validate_fantacalcio_data(df_stats)

    print(f"\n🔗 COMBINING FANTACALCIO DATA (TUTTI SHEETS ONLY)")
    print("=" * 50)

    # Extract season from filename
    def extract_season(filename):
        # Extract year from filename like "Statistiche_Fantacalcio_Stagione_2015_16_Italia.xlsx"
        parts = filename.split('_')
        for i, part in enumerate(parts):
            if part == 'Stagione' and i + 1 < len(parts):
                return parts[i + 1] + '_' + parts[i + 2]  # Return "2015_16"
        return filename  # Fallback

    season_dataframes = []

    print(f"📋 Processing 'Tutti' sheets...")

    for season_file, sheets in df_stats.items():
        df = sheets['Tutti'].copy()

        # Add season information
        season_year = extract_season(season_file)
        df['Stagione'] = season_year
        df['File_Origine'] = season_file

        season_dataframes.append(df)
        print(f"   ├── Added {season_year}: {df.shape[0]} players")

    # Combine all seasons
    combined_df = pd.concat(season_dataframes, ignore_index=True)

    print(f"   └── ✅ Combined: {combined_df.shape[0]} total players across {len(season_dataframes)} seasons")

    # Summary
    print(f"\n📈 COMBINATION SUMMARY:")
    print("-" * 30)
    seasons = combined_df['Stagione'].nunique()
    total_players = len(combined_df)
    avg_per_season = total_players / seasons

    print(f"   • Total players: {total_players:,}")
    print(f"   • Seasons: {seasons}")
    print(f"   • Average players per season: {avg_per_season:.0f}")
    print(f"   • Columns: {combined_df.shape[1]} (18 original + 2 added)")

    # Show season breakdown
    print(f"\n   Season breakdown:")
    season_counts = combined_df['Stagione'].value_counts().sort_index()
    for season, count in season_counts.items():
        print(f"     • {season}: {count} players")

    return combined_df

def generate_stats_dataframe(path_stats_files: str) -> pd.DataFrame:
    # Get all Excel files in the folder
    excel_pattern = os.path.join(path_stats_files, "Statistiche_*.xlsx")
    excel_files = glob.glob(excel_pattern)

    if not excel_files:
        print(f"No Excel files found in {path_stats_files}")
        return {}

    print(f"Found Excel files: {[os.path.basename(f) for f in excel_files]}")

    dataframes = {}

    for file_path in excel_files:
        try:
            # Get just the filename without the full path
            filename = os.path.basename(file_path)

            # Read Excel file - check if it has multiple sheets
            excel_file = pd.ExcelFile(file_path)

            if len(excel_file.sheet_names) == 1:
                # Single sheet - read directly
                df = pd.read_excel(file_path, header=1)
                dataframes[filename] = df
                print(f"Successfully read {filename}: {df.shape[0]} rows, {df.shape[1]} columns")
            else:
                # Multiple sheets - read all sheets
                sheets = {}
                for sheet_name in excel_file.sheet_names:
                    sheet_df = pd.read_excel(file_path, sheet_name=sheet_name, header=1)
                    sheets[sheet_name] = sheet_df
                    print(f"  Sheet '{sheet_name}': {sheet_df.shape[0]} rows, {sheet_df.shape[1]} columns")

                dataframes[filename] = sheets
                print(f"Successfully read {filename} with {len(sheets)} sheets")

        except Exception as e:
            print(f"Error reading {filename}: {str(e)}")

    return __combine_fantacalcio_data(dataframes, validate_first=True)


def main():
    base_path = Path(__file__).resolve().parents[2]
    df_final_stats = generate_stats_dataframe(str(base_path / "data/raw/statistiche_italia"))

    output_path = base_path / "data/dataframe/stats.parquet"
    df_final_stats.to_parquet(output_path, engine="pyarrow", index=False)
    print(f"\n✓ Written {len(df_final_stats)} rows to {output_path}")


if __name__ == "__main__":
    main()

