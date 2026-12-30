"""Tests for the dashboard page. The API is replaced by the test version."""

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from test_api import KEY, client  # noqa: F401
from test_queries import connection, loaded  # noqa: F401


@pytest.fixture
def page(client, monkeypatch):  # noqa: F811
    def fake_get(url, params, headers, timeout):
        return client.get(url.replace("http://127.0.0.1:8010", ""), params=params, headers=headers)

    monkeypatch.setattr(httpx, "get", fake_get)
    return AppTest.from_file("../app/dashboard.py", default_timeout=30)


def test_page_shows_open_invoices(page):
    page.run()
    assert not page.exception
    assert [metric.value for metric in page.metric] == ["2", "400.00"]


def test_search_changes_the_numbers(page):
    page.run()
    page.text_input[0].set_value("blue").run()
    assert [metric.value for metric in page.metric] == ["1", "100.00"]


def test_no_match_gives_a_hint(page):
    page.run()
    page.text_input[0].set_value("nobody").run()
    assert "No invoices match" in page.info[0].value


def test_api_not_running_gives_a_clear_message(page, monkeypatch):
    def broken(*args, **kwargs):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(httpx, "get", broken)
    page.run()
    assert "The API is not running" in page.error[0].value
