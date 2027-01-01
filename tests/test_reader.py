"""Tests for the database user that can only read."""

import psycopg
import pytest

from app.database import connect


def test_reader_can_read_invoices():
    with connect() as connection:
        assert connection.execute("SELECT count(*) AS number FROM invoices").fetchone()["number"] >= 0


@pytest.mark.parametrize("command", [
    "DELETE FROM invoice_daily_status",
    "UPDATE invoices SET amount = 1",
    "DROP TABLE vendors",
    "CREATE TABLE public.mine (number int)",
    "SELECT * FROM rejected_rows",
])
def test_reader_is_refused_even_without_the_read_only_lock(command):
    with connect() as connection:
        connection.execute("SET TRANSACTION READ WRITE")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute(command)
