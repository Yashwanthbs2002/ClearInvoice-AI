"""Tests for the daily question limit."""

from datetime import date

from app import assistant_api
from app.daily_limit import DailyLimit
from test_assistant_api import ASK, ai_client  # noqa: F401


def test_limit_starts_again_the_next_day():
    limit = DailyLimit(2)
    monday, tuesday = date(2026, 1, 5), date(2026, 1, 6)
    assert [limit.take(monday) for _ in range(3)] == [True, True, False]
    assert limit.take(tuesday)


def test_api_stops_after_the_last_question(ai_client, monkeypatch):  # noqa: F811
    limit = DailyLimit(1)
    monkeypatch.setattr(assistant_api, "get_limit", lambda: limit)
    assert ai_client.post("/ask", json=ASK).status_code == 200
    assert ai_client.post("/ask", json=ASK).status_code == 429
