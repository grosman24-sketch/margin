"""
Pulls the previous business day's initial margin requirement from the
Morgan Stanley and Bank of America daily reports and appends them to the
Significant Margin Increase Tracking Document.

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
    offset = {0: 3, 6: 2}.get(today.weekday(), 1)  # Mon->Fri, Sun->Fri, else back 1 day
    return today - timedelta(days=offset)


def read_csv_cell(path: str, row: int, col: int) -> str:
    """row/col are 1-indexed, spreadsheet-style (row 1 = header)."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    return rows[row - 1][col - 1]


def find_one_file(folder: str, pattern: str) -> str:
    matches = glob.glob(os.path.join(folder, pattern))
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' in {folder}")
    if len(matches) > 1:
        raise RuntimeError(f"Multiple files matched '{pattern}' in {folder}: {matches}")
    return matches[0]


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
        baml_value = read_csv_cell(baml_path, config.BAML_ROW, config.BAML_COL)

        try:
            wb = openpyxl.load_workbook(config.MASTER_PATH)
        except PermissionError:
            raise PermissionError(f"Master file is open/locked: {config.MASTER_PATH}")

        ws = wb[config.MASTER_SHEET]
        target_row = next_empty_row(ws, config.MS_MASTER_COL, config.FIRST_DATA_ROW)

        for col_letter, value in (
            (config.MS_MASTER_COL, float(ms_value)),
            (config.BAML_MASTER_COL, float(baml_value)),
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
            f"BAML={baml_value} (from {os.path.basename(baml_path)})"
        )

    except Exception as e:
        logging.error(f"FAILED (report date {report_date:%Y-%m-%d}): {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
