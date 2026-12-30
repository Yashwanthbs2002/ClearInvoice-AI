"""Print the daily report: what changed, and which reasons block the most money."""

from pathlib import Path

import psycopg

from load_file import Settings

CHANGES_SQL = Path("sql/daily_changes.sql")

OPEN_BY_REASON = """
    SELECT reason, count(*), sum(amount)
    FROM invoice_daily_status JOIN invoices USING (invoice_number)
    WHERE report_date = (SELECT max(report_date) FROM invoice_daily_status)
      AND status <> 'Approved'
    GROUP BY reason
    ORDER BY sum(amount) DESC
"""


def print_table(title, rows):
    print(f"\n{title}")
    for name, count, amount in rows:
        print(f"  {name:<22} {count:>4} invoices {amount:>15,.2f}")


def main():
    settings = Settings()
    with psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user=settings.db_user, password=settings.db_password,
    ) as connection:
        day = connection.execute("SELECT max(report_date) FROM invoice_daily_status").fetchone()[0]
        changes = connection.execute(CHANGES_SQL.read_text(encoding="utf-8")).fetchall()
        reasons = connection.execute(OPEN_BY_REASON).fetchall()

    print(f"Daily report for {day}")
    print_table("Changes since the last report", changes)
    print_table("Open invoices by reason", reasons)


if __name__ == "__main__":
    main()
