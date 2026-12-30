"""Tests that use PostgreSQL. Everything is undone at the end of each test."""

from datetime import date
from pathlib import Path

import psycopg
import pytest

from load_file import Settings, save
from test_checks import GOOD_ROW

MONDAY, TUESDAY = date(2026, 1, 5), date(2026, 1, 6)


@pytest.fixture
def connection():
    settings = Settings()
    connection = psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user=settings.db_user, password=settings.db_password,
    )
    # A separate, empty schema, so the tests never see or touch the real tables.
    connection.execute("CREATE SCHEMA test_run")
    connection.execute("SET LOCAL search_path TO test_run")
    connection.execute(Path("sql/001_create_tables.sql").read_text(encoding="utf-8"))
    yield connection
    connection.rollback()
    connection.close()


def invoice(number, status="Pending"):
    return GOOD_ROW | {"invoice_number": number, "status": status}


def test_loading_twice_does_not_double_rows(connection):
    for _ in range(2):
        save(connection, "monday.csv", MONDAY, [invoice("A"), invoice("B")], [])
    count = connection.execute("SELECT count(*) FROM invoice_daily_status").fetchone()[0]
    assert count == 2


def test_daily_changes(connection):
    monday = [invoice("A"), invoice("B"), invoice("C")]
    tuesday = [invoice("A"), invoice("B", "Approved"), invoice("D")]  # C disappeared
    save(connection, "monday.csv", MONDAY, monday, [])
    save(connection, "tuesday.csv", TUESDAY, tuesday, [])

    rows = connection.execute(Path("sql/daily_changes.sql").read_text(encoding="utf-8")).fetchall()

    assert {change: count for change, count, _ in rows} == {
        "Still open": 1, "Approved today": 1, "New today": 1, "Missing from file": 1,
    }
