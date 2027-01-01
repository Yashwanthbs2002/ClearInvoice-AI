"""Create the ClearInvoice database, its user and its tables. Safe to run again."""

import secrets
from getpass import getpass
from pathlib import Path

import psycopg
from psycopg import sql

from add_reader import add_reader

HOST, PORT = "localhost", 5432
DATABASE = "clearinvoice"
APP_USER = "clearinvoice_app"
ENV_FILE = Path(".env")
TABLES_FILE = Path("sql/001_create_tables.sql")


def create_user_and_database(admin_password, app_password):
    with psycopg.connect(
        host=HOST, port=PORT, user="postgres", password=admin_password,
        dbname="postgres", autocommit=True,
    ) as connection:
        found = connection.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = %s", [APP_USER]
        ).fetchone()
        command = "ALTER ROLE {} LOGIN PASSWORD {}" if found else "CREATE ROLE {} LOGIN PASSWORD {}"
        connection.execute(
            sql.SQL(command).format(sql.Identifier(APP_USER), sql.Literal(app_password))
        )
        print("User ready")

        found = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", [DATABASE]
        ).fetchone()
        if not found:
            connection.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(DATABASE), sql.Identifier(APP_USER)
                )
            )
        print("Database ready")


def save_settings(app_password):
    ENV_FILE.write_text(
        f"DB_HOST={HOST}\nDB_PORT={PORT}\nDB_NAME={DATABASE}\n"
        f"DB_USER={APP_USER}\nDB_PASSWORD={app_password}\n"
        f"APP_API_KEY={secrets.token_urlsafe(32)}\n",
        encoding="utf-8",
    )
    print("Settings saved in .env")


def create_tables(app_password):
    with psycopg.connect(
        host=HOST, port=PORT, user=APP_USER, password=app_password, dbname=DATABASE
    ) as connection:
        if connection.execute("SELECT to_regclass('public.vendors')").fetchone()[0] is None:
            connection.execute(TABLES_FILE.read_text(encoding="utf-8"))
        rows = connection.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
        ).fetchall()
    print("Tables:", ", ".join(name for (name,) in rows))


def main():
    if ENV_FILE.exists():
        print("Note: the old .env will be replaced")
    admin_password = getpass("postgres password (nothing shows while you type): ")
    app_password = secrets.token_urlsafe(24)
    try:
        create_user_and_database(admin_password, app_password)
    except psycopg.OperationalError as error:
        raise SystemExit(f"Could not set up the database. Check the postgres password and run this again.\n{error}")
    save_settings(app_password)
    create_tables(app_password)
    add_reader(admin_password)


if __name__ == "__main__":
    main()
