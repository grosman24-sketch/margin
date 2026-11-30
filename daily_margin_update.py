"""
Pulls the previous business day's initial margin requirement from the
Morgan Stanley and Bank of America daily reports, plus the latest NAV from
the fund administrator, and appends them to the Significant Margin Increase
Tracking Document.

Run daily at 9am on business days via Windows Task Scheduler.
Configuration is in CONFIG.py (same folder) - edit paths/rows there, not here.
"""

import csv
import glob
import logging
import os
import sys
from datetime import datetime, timedelta

import openpyxl

import config

logging.basicConfig(
    filename=config.LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def previous_business_day(today: datetime) -> datetime:
    candidate = today - timedelta(days=1)
    while candidate.weekday() >= 5 or candidate.date() in config.MARKET_HOLIDAYS:
        candidate -= timedelta(days=1)
    return candidate


def read_csv_cell(path: str, row: int, col: int) -> str:
    """row/col are 1-indexed, spreadsheet-style (row 1 = header)."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    return rows[row - 1][col - 1]


def read_last_csv_row_cell(path: str, col: int) -> str:
    """col is 1-indexed. Returns that column's value from the last non-blank row."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.reader(f) if any(cell.strip() for cell in r)]
    return rows[-1][col - 1]


def read_csv_value_by_match(path: str, match_cols: dict, value_col: int) -> str:
    """
    match_cols: {1-indexed column -> expected value}. Finds the single row where
    every one of those columns matches, and returns value_col (1-indexed) from it.
    Used when the row number itself isn't stable, but certain columns reliably
    label the row we want.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    matches = [
        r for r in rows
        if all(len(r) > c - 1 and r[c - 1] == v for c, v in match_cols.items())
    ]
    if not matches:
        raise ValueError(f"No row matching {match_cols} found in {path}")
    if len(matches) > 1:
        raise ValueError(f"Multiple rows matched {match_cols} in {path}")
    return matches[0][value_col - 1]


def find_one_file(folder: str, pattern: str) -> str:
    matches = glob.glob(os.path.join(folder, pattern))
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' in {folder}")
    if len(matches) > 1:
        raise RuntimeError(f"Multiple files matched '{pattern}' in {folder}: {matches}")
    return matches[0]


def find_latest_file(folder: str, pattern: str) -> str:
    """Like find_one_file, but when several files match, takes the most recently modified."""
    matches = glob.glob(os.path.join(folder, pattern))
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' in {folder}")
    return max(matches, key=os.path.getmtime)


def next_empty_row(ws, col_letter: str, start_row: int) -> int:
    row = start_row
    while ws[f"{col_letter}{row}"].value is not None:
        row += 1
    return row


def main():
    today = datetime.now()
    if today.weekday() >= 5:
        logging.info("Weekend - skipping run.")
        return

    report_date = previous_business_day(today)

    try:
        ms_filename = config.MS_FILENAME_TEMPLATE.format(date=report_date)
        ms_path = os.path.join(config.MS_FOLDER, ms_filename)
        if not os.path.exists(ms_path):
            raise FileNotFoundError(f"Morgan Stanley file not found: {ms_path}")
        ms_value = read_csv_cell(ms_path, config.MS_ROW, config.MS_COL)

        baml_pattern = config.BAML_FILENAME_GLOB.format(date=report_date)
        baml_path = find_one_file(config.BAML_FOLDER, baml_pattern)
        baml_value = read_csv_value_by_match(baml_path, config.BAML_MATCH_COLS, config.BAML_VALUE_COL)

        nav_path = find_latest_file(config.NAV_FOLDER, config.NAV_FILENAME_GLOB)
        nav_value = read_last_csv_row_cell(nav_path, config.NAV_VALUE_COL)

        try:
            wb = openpyxl.load_workbook(config.MASTER_PATH)
        except PermissionError:
            raise PermissionError(f"Master file is open/locked: {config.MASTER_PATH}")

        ws = wb[config.MASTER_SHEET]
        target_row = next_empty_row(ws, config.MS_MASTER_COL, config.FIRST_DATA_ROW)

        for col_letter, value in (
            (config.MS_MASTER_COL, float(ms_value)),
            (config.BAML_MASTER_COL, float(baml_value)),
            (config.NAV_MASTER_COL, float(nav_value)),
        ):
            cell = ws[f"{col_letter}{target_row}"]
            cell.value = value
            cell.number_format = ws[f"{col_letter}{target_row - 1}"].number_format

        try:
            wb.save(config.MASTER_PATH)
        except PermissionError:
            raise PermissionError(f"Could not save master file - likely open elsewhere: {config.MASTER_PATH}")

        logging.info(
            f"Success: row {target_row} - MS={ms_value} (from {os.path.basename(ms_path)}), "
            f"BAML={baml_value} (from {os.path.basename(baml_path)}), "
            f"NAV={nav_value} (from {os.path.basename(nav_path)})"
        )

    except Exception as e:
        logging.error(f"FAILED (report date {report_date:%Y-%m-%d}): {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
