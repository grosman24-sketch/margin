"""
Settings for daily_margin_update.py. Edit values here, not in the main script.
"""

# --- Morgan Stanley ---------------------------------------------------------
MS_FOLDER = r"\\172.31.44.8\ms\download"
MS_FILENAME_TEMPLATE = "TB-RTM054AX.{date:%Y%m%d}.csv"
MS_ROW = 2   # spreadsheet-style, 1-indexed (row 1 = header)
MS_COL = 7   # column G = House_Requirement_Current

# --- Bank of America ---------------------------------------------------------
BAML_FOLDER = r"\\172.31.44.8\gr-jy\baml"
# Trailing "*" because the run-time suffix at the end of the filename varies daily.
BAML_FILENAME_GLOB = "83323.NewSMIMarginSummaryCSVReport.{date:%Y.%m.%d}.csv.*"
# The row number for this isn't stable - rows above it get added/omitted
# depending on the account's activity that day. Match on the actual column
# values instead: H=Category, I=Type, J=SubType.
BAML_MATCH_COLS = {8: "House Margin", 9: "Margin Requirement", 10: "Total"}
BAML_VALUE_COL = 11  # column K = CurrentDay

# --- NAV (fund administrator) ------------------------------------------------
NAV_FOLDER = r"\\172.31.44.8\hsv\download\Outgoing"
# Both the period range and the run timestamp in the filename vary, so match
# on the fixed prefix and always take whichever matching file is newest.
NAV_FILENAME_GLOB = "TWBMF_FormPfRor_for_*.csv"
NAV_VALUE_COL = 2  # column B = Total NAV (Base); always use the file's LAST data row
NAV_MASTER_COL = "C"

# --- Master tracking workbook -------------------------------------------------
# NOTE: confirm this is the exact file name/extension (.xlsx) on disk.
MASTER_PATH = (
    r"D:\S3\Compliance\Filings\Form PF\New Reporting Requirements"
    r"\Significant Margin Increase Tracking Document.xlsx"
)
MASTER_SHEET = "Sheet1"
MS_MASTER_COL = "F"
BAML_MASTER_COL = "G"
FIRST_DATA_ROW = 636  # first row the script is allowed to write to

# --- Logging ------------------------------------------------------------------
LOG_PATH = (
    r"D:\S3\Compliance\Filings\Form PF\New Reporting Requirements"
    r"\margin_update_log.txt"
)
