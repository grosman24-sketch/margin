# Daily Margin Update

Pulls the previous business day's initial margin requirement from the Morgan
Stanley and Bank of America daily reports and appends the two values to the
"Significant Margin Increase Tracking Document" master workbook.

- Morgan Stanley: `TB-RTM054AX.YYYYMMDD.csv`, cell G2 (House Requirement, Current) -> master column F
- Bank of America: `83323.NewSMIMarginSummaryCSVReport.YYYY.MM.DD.csv.*`, cell K14 (House Margin > Margin Requirement > Total > CurrentDay) -> master column G
- NAV (fund administrator): `TWBMF_FormPfRor_for_*.csv`, last data row's column B (Total NAV (Base)) -> master column C
- Goldman Sachs: not wired up yet - out of scope for this pass.

Both broker files reflect the **previous business day's** position but land
in the folder the following business day morning, so the script always looks
for yesterday's date (or Friday's, if run on a Monday). The NAV file's own
date range and run-timestamp both shift unpredictably, so instead of
computing an exact expected filename, the script just takes whichever file
matching `TWBMF_FormPfRor_for_*.csv` was modified most recently, and reads
the value from its last data row - it arrives by 7am, well before the 9am run.

Each run finds the first empty row in column F starting at row 636 and writes
all three values (F, G, and C) to that same row. It never touches any other
column - dates and any formulas in the master sheet are expected to already
be filled in ahead of time.

## Setup on the machine that will run this (must have access to both UNC
paths and the D: drive)

1. Copy this folder (`daily_margin_update.py`, `config.py`, `requirements.txt`)
   to the machine, e.g. `C:\Scripts\daily_margin_update\`.
2. Confirm Python is installed and find its full path:
   ```
   where /r C:\ python.exe
   ```
   Note the path (e.g. `C:\Python311\python.exe`) - Task Scheduler will call
   this directly so it doesn't depend on PATH.
3. Install the one dependency:
   ```
   C:\Python311\python.exe -m pip install -r requirements.txt
   ```
4. Open `config.py` and double-check every path, especially:
   - `MASTER_PATH` - confirm the exact file name and `.xlsx` extension on disk.
   - `LOG_PATH` - where failures get written; change if you want it elsewhere.
5. Do a manual test run before scheduling anything:
   ```
   C:\Python311\python.exe C:\Scripts\daily_margin_update\daily_margin_update.py
   ```
   Check `margin_update_log.txt` for a `Success` line, and confirm the master
   workbook got the right values in the right row.

## Task Scheduler setup

1. Open Task Scheduler -> **Create Task** (not "Create Basic Task").
2. **General** tab:
   - Name: `Daily Margin Update`
   - "Run whether user is logged on or not"
   - Configure for the OS in use, and run as a user account that has access
     to `\\172.31.44.8\ms\download`, `\\172.31.44.8\gr-jy\baml`, and the `D:`
     drive path.
3. **Triggers** tab -> New:
   - Begin the task: **On a schedule**, **Weekly**
   - Recur every 1 week, check **Mon, Tue, Wed, Thu, Fri** only
   - Start time: 9:00:00 AM
4. **Actions** tab -> New:
   - Program/script: full path to `python.exe` (from step 2 above)
   - Add arguments: full path to `daily_margin_update.py`, in quotes
   - Start in: the script's folder
5. **Settings** tab:
   - Check "Run task as soon as possible after a scheduled start is missed"
6. Save, then right-click the task -> **Run** to test it fires correctly.

## Failure handling

If a source file is missing, unreadable, or the master workbook is locked
(open in Excel) at run time, the script logs an `ERROR` line to `LOG_PATH`
and exits without writing anything - it never writes partial/incorrect data.
No email or push notification is sent; check the log file if a day's values
look missing.

## Known limitation

The "previous business day" calculation only skips weekends, not market
holidays. On a day after a holiday, the script will look for a file dated
the immediately preceding weekday, which won't exist - this fails safely
(logs an error, writes nothing) rather than pulling the wrong day's data,
but will need manual entry for that day.
