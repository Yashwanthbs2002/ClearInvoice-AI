"""Load every daily file that is not in the database yet, oldest first."""

import csv
from datetime import date
from pathlib import Path

import psycopg

from load_file import Settings, save, split_rows

DATA_FOLDER = Path("data/sample")


def load_new_files(connection):
    """Load each new file in its own transaction and return how many there were."""
    rows = connection.execute("SELECT DISTINCT file_name FROM load_runs").fetchall()
    already_loaded = {name for (name,) in rows}

    # The date is in the file name, so sorting by name also sorts by day.
    new_files = [
        path for path in sorted(DATA_FOLDER.glob("invoices_*.csv"))
        if path.name not in already_loaded
    ]
    for path in new_files:
        report_date = date.fromisoformat(path.stem.removeprefix("invoices_"))
        with path.open(newline="", encoding="utf-8") as file:
            good, bad = split_rows(csv.DictReader(file))
        with connection.transaction():
            save(connection, path.name, report_date, good, bad)
        print(f"{path.name}: {len(good)} loaded, {len(bad)} rejected")
    return len(new_files)


def main():
    settings = Settings()
    with psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user=settings.db_user, password=settings.db_password, autocommit=True,
    ) as connection:
        count = load_new_files(connection)
        days, invoices, daily_rows = connection.execute(
            """SELECT count(DISTINCT report_date), count(DISTINCT invoice_number), count(*)
               FROM invoice_daily_status"""
        ).fetchone()
    print(f"New files: {count}")
    print(f"Database: {days} days, {invoices} invoices, {daily_rows} daily rows")


if __name__ == "__main__":
    main()
