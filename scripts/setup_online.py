"""Fill the free online database on Neon, and prepare the settings for Streamlit Cloud. Safe to run again."""

import json
import secrets
from getpass import getpass
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg.conninfo import conninfo_to_dict

from add_reader import READER, create_reader
from load_new_files import load_new_files

TABLES_FILE = Path("sql/001_create_tables.sql")
SECRETS_FILE = Path("data/private/streamlit_secrets.toml")  # data/private is never on GitHub


def read_address(text):
    """Check the connection string from Neon and return its parts."""
    try:
        parts = conninfo_to_dict(text.strip().removeprefix("psql ").strip("'\" "))
    except psycopg.ProgrammingError:
        parts = {}
    if not {"host", "user", "password", "dbname"} <= set(parts) or "." not in parts["host"]:
        raise SystemExit("STOPPED: this is not the full connection string from Neon.")
    # The address with "-pooler" does not accept the app's read-only option.
    parts["host"] = parts["host"].replace("-pooler.", ".", 1)
    return parts | {"sslmode": "require"}


def ask_app_password():
    while True:
        first = getpass("New password for the app's visitors, 12 characters or more: ")
        if len(first) < 12:
            print("Too short. Try again.")
        elif first != getpass("The same password again: "):
            print("They are different. Try again.")
        else:
            return first


def secrets_text(parts, reader_password, app_password, gemini_key):
    """The owner's password is left out, because the app must not be able to change data."""
    settings = {
        "DB_HOST": parts["host"], "DB_NAME": parts["dbname"], "DB_SSLMODE": "require",
        "DB_READER_USER": READER, "DB_READER_PASSWORD": reader_password,
        "APP_API_KEY": secrets.token_urlsafe(32), "APP_PASSWORD": app_password,
        "GEMINI_API_KEY": gemini_key, "RUN_API": "yes",
    }
    return "".join(f"{name} = {json.dumps(value)}\n" for name, value in settings.items())


def fill_database(parts, reader_password):
    with psycopg.connect(**parts, autocommit=True, connect_timeout=30) as connection:
        if connection.execute("SELECT to_regclass('public.vendors')").fetchone()[0] is None:
            connection.execute(TABLES_FILE.read_text(encoding="utf-8"))
        with connection.pipeline():  # sends many rows at once, because the database is far away
            load_new_files(connection)
        create_reader(connection, reader_password)

    reader = parts | {"user": READER, "password": reader_password}
    with psycopg.connect(**reader, connect_timeout=30) as connection:
        count = connection.execute("SELECT count(*) FROM invoices").fetchone()[0]
    print(f"Online database ready: {count} invoices, read with the read-only user")


def main():
    gemini_key = dotenv_values(".env").get("GEMINI_API_KEY")
    if not gemini_key:
        raise SystemExit("STOPPED: no Gemini key yet. Run: python -m app.set_gemini_key")
    parts = read_address(getpass("Neon connection string (nothing shows while you paste): "))
    app_password = ask_app_password()
    reader_password = secrets.token_urlsafe(24)
    try:
        fill_database(parts, reader_password)
    except psycopg.OperationalError:
        raise SystemExit("STOPPED: could not reach Neon. Copy the connection string again.")
    SECRETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SECRETS_FILE.write_text(
        secrets_text(parts, reader_password, app_password, gemini_key), encoding="utf-8"
    )
    print("ONLINE SETTINGS SAVED")


if __name__ == "__main__":
    main()
