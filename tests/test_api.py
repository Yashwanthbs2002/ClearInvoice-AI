"""Tests for the API. They use the empty test tables, never the real ones."""

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.api import app, get_connection
from test_queries import connection, loaded  # noqa: F401

KEY = "a-test-key-that-is-long-enough"


@pytest.fixture
def client(loaded, monkeypatch):  # noqa: F811
    monkeypatch.setenv("APP_API_KEY", KEY)
    app.dependency_overrides[get_connection] = lambda: loaded
    yield TestClient(app, headers={"X-API-Key": KEY})
    app.dependency_overrides.clear()


@pytest.mark.parametrize("key", ["", "wrong"])
def test_wrong_key_is_refused(client, key):
    assert client.get("/invoices", headers={"X-API-Key": key}).status_code == 401


def test_health_needs_no_key(client):
    assert client.get("/health", headers={"X-API-Key": ""}).json() == {"status": "ok"}


def test_search_two_names(client):
    rows = client.get("/invoices", params={"name": ["blue", "sunora"]}).json()
    assert [(row["invoice_number"], row["amount"]) for row in rows] == [("B", "300.00"), ("A", "100.00")]


def test_summary_adds_up(client):
    result = client.get("/summary", params={"group_by": "status"}).json()
    assert (result["invoices"], result["amount"]) == (2, "400.00")


def test_unknown_status_is_refused(client):
    assert client.get("/invoices", params={"status": "Lost"}).status_code == 422


def test_database_down_gives_clear_message(client):
    def broken():
        raise psycopg.OperationalError("secret details")

    app.dependency_overrides[get_connection] = broken
    response = client.get("/invoices")
    assert response.status_code == 503
    assert "secret" not in response.text
