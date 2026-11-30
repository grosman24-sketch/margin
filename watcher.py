"""
Persistent watcher that triggers daily_margin_update.main() at/after 9am on
weekdays. Meant to be launched from the Windows Startup folder (runs once per
login, in the background) instead of Task Scheduler, since Task Scheduler
cannot execute tasks for this account (missing "Log on as a batch job"
right, which only an administrator can grant).

This process must stay running in the background all day for it to work -
don't close it from Task Manager. It relaunches automatically next login.
"""

import time
from datetime import date, datetime
from pathlib import Path

import daily_margin_update as job

STATE_FILE = Path(__file__).with_name("watcher_last_run.txt")
RUN_HOUR = 9
RUN_MINUTE = 0
POLL_SECONDS = 30


def read_last_run_date():
    if STATE_FILE.exists():
        text = STATE_FILE.read_text().strip()
        if text:
            return date.fromisoformat(text)
    return None


def write_last_run_date(d: date) -> None:
    STATE_FILE.write_text(d.isoformat())


def main():
    while True:
        now = datetime.now()
        is_weekday = now.weekday() < 5
        past_run_time = (now.hour, now.minute) >= (RUN_HOUR, RUN_MINUTE)
        if is_weekday and past_run_time and read_last_run_date() != now.date():
            # job.main() calls sys.exit(1) on failure (SystemExit, not Exception) -
            # catch everything here so one bad day can't kill this background
            # process. daily_margin_update.py already logs the real error itself.
            try:
                job.main()
            except BaseException:
                pass
            write_last_run_date(now.date())
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
