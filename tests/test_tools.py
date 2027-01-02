"""Tests for the agent's tools. No LLM is needed."""

from contextlib import nullcontext

import pytest
from pydantic import ValidationError

from app import tools
from test_database import connection  # noqa: F401
from test_queries import loaded  # noqa: F401


@pytest.fixture
def database(loaded, monkeypatch):  # noqa: F811
    monkeypatch.setattr(tools, "connect", lambda: nullcontext(loaded))


def test_totals_are_open_invoices_by_reason(database):
    result = tools.invoice_totals.invoke({})
    assert "name_check" not in result  # nothing to check, so nothing to misread
    assert (result["invoices"], result["amount"]) == (2, "400.00")
    assert result["groups"][0] == {"name": "Packing list error", "invoices": 1, "amount": "300.00"}


def test_unknown_name_is_reported(database):
    result = tools.invoice_totals.invoke({"names": ["blue", "blukite"]})
    assert (result["invoices"], result["name_check"]["blukite"]) == (1, "not known")


def test_known_vendor_without_open_invoices_is_not_unknown(database):
    form = {"names": ["sun"], "statuses": ["Pending"]}
    result = tools.invoice_totals.invoke(form)
    assert (result["invoices"], result["amount"]) == (0, "0.00")
    assert result["name_check"] == {"sun": "known: Sun Dial (brand Sunora)"}


def test_list_is_cut_but_the_count_is_not(database, monkeypatch):
    monkeypatch.setattr(tools, "MAX_ROWS", 1)
    result = tools.invoice_list.invoke({})
    assert result["invoices"] == 2
    assert [row["invoice_number"] for row in result["shown"]] == ["B"]


@pytest.mark.parametrize("form", [
    {"statuses": ["Lost"]}, {"reasons": ["Made up"]}, {"group_by": "amount; DROP TABLE invoices"},
])
def test_wrong_form_is_refused(form):
    with pytest.raises(ValidationError):
        tools.invoice_totals.invoke(form)


def test_guide_search_uses_the_known_reason():
    form = {"question": "How do we fix it?", "reason": "Packing list error"}
    result = tools.guide_search.invoke(form)
    assert all(part["source"].startswith("Packing list error") for part in result)
