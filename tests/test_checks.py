"""Tests for the row checks. They need no database."""

import pytest

from load_file import find_problem, split_rows

GOOD_ROW = {
    "invoice_number": "INV-1", "vendor_code": "V1", "vendor_name": "Test Vendor",
    "brand": "Test Brand", "category": "Home", "invoice_date": "2026-12-30",
    "amount": "100.50", "status": "Pending", "reason": "PO mismatch", "comment": "",
}


def test_good_row_has_no_problem():
    assert find_problem(GOOD_ROW, seen=set()) is None


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"vendor_code": ""}, "vendor_code is empty"),
        ({"amount": ""}, "amount is not a number"),
        ({"amount": "-5"}, "amount must be more than zero"),
        ({"invoice_date": "30/12/2026"}, "invoice_date is not a date"),
        ({"status": "Unknown"}, "status is not known"),
        ({"reason": ""}, "reason is empty"),
    ],
)
def test_bad_row_is_explained(change, problem):
    assert find_problem(GOOD_ROW | change, seen=set()) == problem


def test_second_copy_is_rejected():
    good, bad = split_rows([GOOD_ROW, GOOD_ROW])
    assert len(good) == 1
    assert bad[0][:2] == (3, "invoice is repeated in this file")
