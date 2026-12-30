"""Tests for the invoice search. They use the empty test tables from test_database."""

import psycopg
import pytest
from psycopg.rows import dict_row

from app.database import connect
from app.queries import find_invoices, make_filters, totals_by
from load_file import save
from test_database import MONDAY, TUESDAY, connection, invoice  # noqa: F401


@pytest.fixture
def loaded(connection):  # noqa: F811
    blue = {"vendor_code": "V1", "vendor_name": "Blue Kite", "brand": "Kitewave"}
    sun = {"vendor_code": "V2", "vendor_name": "Sun Dial", "brand": "Sunora"}
    save(connection, "monday.csv", MONDAY, [invoice("OLD") | blue], [])
    save(connection, "tuesday.csv", TUESDAY, [
        invoice("A") | blue | {"amount": "100"},
        invoice("B", "Rejected") | sun | {"amount": "300", "reason": "Packing list error"},
        invoice("C", "Approved") | sun | {"amount": "900", "reason": ""},
    ], [])
    connection.row_factory = dict_row
    return connection


def numbers(rows):
    return [row["invoice_number"] for row in rows]


def test_only_open_invoices_of_the_newest_day(loaded):
    assert numbers(find_invoices(loaded, make_filters())) == ["B", "A"]


@pytest.mark.parametrize(
    ("names", "expected"),
    [(["blue"], ["A"]), (["SUNORA"], ["B"]), (["blue", "sun"], ["B", "A"]), (["nobody"], []), (["%"], [])],
)
def test_search_by_vendor_or_brand(loaded, names, expected):
    assert numbers(find_invoices(loaded, make_filters(names))) == expected


def test_totals_by_reason(loaded):
    rows = totals_by(loaded, "reason", make_filters())
    assert [(row["name"], row["invoices"], int(row["amount"])) for row in rows] == [
        ("Packing list error", 1, 300), ("PO mismatch", 1, 100),
    ]


def test_unknown_group_is_refused(loaded):
    with pytest.raises(ValueError):
        totals_by(loaded, "amount; DROP TABLE invoices", make_filters())


def test_app_connection_cannot_change_data():
    with connect() as app_connection, pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
        app_connection.execute("DELETE FROM invoice_daily_status")
