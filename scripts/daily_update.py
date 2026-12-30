"""The daily job: load new files, save the report, and warn if today's file is late."""

import logging
from datetime import date
from pathlib import Path

import psycopg

from daily_report import build_report
from load_file import Settings
from load_new_files import load_new_files

REPORT_FOLDER = Path("reports")


def run(settings):
    with psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user=settings.db_user, password=settings.db_password, autocommit=True,
    ) as connection:
        count = load_new_files(connection)
        day, report = build_report(connection)

    path = REPORT_FOLDER / f"report_{day}.txt"
    path.write_text(report, encoding="utf-8")
    logging.info("%s new files, report saved in %s", count, path.as_posix())
    if day < date.today():
        logging.warning("No file for today yet. The newest one is from %s.", day)
    print(report)


def main():
    REPORT_FOLDER.mkdir(exist_ok=True)
    logging.basicConfig(
        filename=REPORT_FOLDER / "daily_update.log", level=logging.INFO, encoding="utf-8",
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        run(Settings())
    except Exception:
        logging.exception("The daily update failed")
        raise SystemExit("The daily update failed. See reports/daily_update.log")
    print("Daily update complete")


if __name__ == "__main__":
    main()
