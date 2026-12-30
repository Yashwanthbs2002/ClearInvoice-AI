"""Load one daily invoice file into PostgreSQL. Usage: load_file.py <csv file>"""

import csv
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb
from pydantic_settings import BaseSettings, SettingsConfigDict

STATUSES = {"Pending", "Rejected", "Approved"}
REQUIRED = ["invoice_number", "vendor_code", "vendor_name", "brand", "category"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str


def find_problem(row, seen):
    """Return what is wrong with a row, or None if it is good."""
    for column in REQUIRED:
        if not row[column]:
            return f"{column} is empty"
    if row["invoice_number"] in seen:
        return "invoice is repeated in this file"
    try:
        amount = Decimal(row["amount"])
    except InvalidOperation:
        return "amount is not a number"
    if not amount.is_finite() or amount <= 0:
        return "amount must be more than zero"
    try:
        date.fromisoformat(row["invoice_date"])
    except ValueError:
        return "invoice_date is not a date"
    if row["status"] not in STATUSES:
        return "status is not known"
    if row["status"] != "Approved" and not row["reason"]:
        return "reason is empty"
    return None


def split_rows(rows):
    """Separate good rows from bad ones."""
    good, bad, seen = [], [], set()
    for number, row in enumerate(rows, start=2):  # line 1 is the header
        problem = find_problem(row, seen)
        if problem:
            bad.append((number, problem, row))
        else:
            good.append(row)
            seen.add(row["invoice_number"])
    return good, bad


def save(connection, file_name, report_date, good, bad):
    # Remove this day first, so loading a file twice gives the same result.
    connection.execute("DELETE FROM invoice_daily_status WHERE report_date = %s", [report_date])
    for row in good:
        connection.execute(
            """INSERT INTO vendors VALUES (%(vendor_code)s, %(vendor_name)s)
               ON CONFLICT (vendor_code) DO UPDATE SET vendor_name = EXCLUDED.vendor_name""",
            row,
        )
        connection.execute(
            """INSERT INTO invoices
               VALUES (%(invoice_number)s, %(vendor_code)s, %(brand)s, %(category)s,
                       %(invoice_date)s, %(amount)s)
               ON CONFLICT (invoice_number) DO UPDATE SET amount = EXCLUDED.amount""",
            row,
        )
        connection.execute(
            """INSERT INTO invoice_daily_status
               VALUES (%(report_date)s, %(invoice_number)s, %(status)s,
                       NULLIF(%(reason)s, ''), NULLIF(%(comment)s, ''))""",
            row | {"report_date": report_date},
        )
    run_id = connection.execute(
        """INSERT INTO load_runs (file_name, report_date, rows_read, rows_loaded, rows_rejected)
           VALUES (%s, %s, %s, %s, %s) RETURNING load_run_id""",
        [file_name, report_date, len(good) + len(bad), len(good), len(bad)],
    ).fetchone()[0]
    for number, problem, row in bad:
        connection.execute(
            """INSERT INTO rejected_rows (load_run_id, row_number, problem, original_row)
               VALUES (%s, %s, %s, %s)""",
            [run_id, number, problem, Jsonb(row)],
        )


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: load_file.py <csv file>")
    path = Path(sys.argv[1])
    report_date = date.fromisoformat(path.stem.removeprefix("invoices_"))
    with path.open(newline="", encoding="utf-8") as file:
        good, bad = split_rows(csv.DictReader(file))

    settings = Settings()
    # One transaction: either everything is saved, or nothing is.
    with psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user=settings.db_user, password=settings.db_password,
    ) as connection:
        save(connection, path.name, report_date, good, bad)
        summary = connection.execute(
            """SELECT status, count(*), sum(amount)
               FROM invoice_daily_status JOIN invoices USING (invoice_number)
               WHERE report_date = %s GROUP BY status ORDER BY status""",
            [report_date],
        ).fetchall()

    print(f"{path.name}: {len(good)} loaded, {len(bad)} rejected")
    for number, problem, _ in bad:
        print(f"  line {number}: {problem}")
    for status, count, amount in summary:
        print(f"{status}: {count} invoices, {amount:,.2f}")


if __name__ == "__main__":
    main()
