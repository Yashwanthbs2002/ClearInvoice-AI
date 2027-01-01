"""Create the database user that can only read. The API and the agent use it. Safe to run again."""

import secrets
from getpass import getpass
from pathlib import Path

import psycopg
from psycopg import sql

from load_file import Settings

READER = "clearinvoice_reader"
TABLES = ["vendors", "invoices", "invoice_daily_status"]  # not the load log or the rejected rows
ENV_FILE = Path(".env")


def create_reader(admin_password, reader_password):
    settings = Settings()
    with psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user="postgres", password=admin_password,
    ) as connection:
        found = connection.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [READER]).fetchone()
        reader = sql.Identifier(READER)
        command = "ALTER ROLE {} LOGIN PASSWORD {}" if found else "CREATE ROLE {} LOGIN PASSWORD {}"
        connection.execute(sql.SQL(command).format(reader, sql.Literal(reader_password)))
        connection.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(reader))
        connection.execute(sql.SQL("GRANT SELECT ON {} TO {}").format(
            sql.SQL(", ").join(sql.Identifier("public", table) for table in TABLES), reader
        ))
        # One slow query must not block the app for long.
        connection.execute(sql.SQL("ALTER ROLE {} SET statement_timeout = '10s'").format(reader))


def save_reader(reader_password):
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    lines = [line for line in lines if not line.startswith("DB_READER_")]
    lines += [f"DB_READER_USER={READER}", f"DB_READER_PASSWORD={reader_password}"]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def add_reader(admin_password):
    reader_password = secrets.token_urlsafe(24)
    create_reader(admin_password, reader_password)
    save_reader(reader_password)
    print("Read-only user ready")


def main():
    try:
        add_reader(getpass("postgres password (nothing shows while you type): "))
    except psycopg.OperationalError:
        raise SystemExit("STOPPED: could not sign in to PostgreSQL. Check the postgres password.")


if __name__ == "__main__":
    main()
