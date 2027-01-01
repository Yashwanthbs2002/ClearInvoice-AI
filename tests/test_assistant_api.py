"""Tests for the AI part of the API. A fake LLM is used, so they cost nothing."""

import pytest
from fastapi.testclient import TestClient

from app.answers import Draft
from app.api import app
from app.assistant_api import get_llm
from test_answers import FakeLlm

KEY = "a-test-key-that-is-long-enough"
ASK = {"question": "What should the vendor do about a packing list error?"}


@pytest.fixture
def ai_client(monkeypatch):
    monkeypatch.setenv("APP_API_KEY", KEY)
    app.dependency_overrides[get_llm] = lambda: FakeLlm(
        Draft(can_answer=True, answer="Upload it as a PDF.", sources=[1])
    )
    yield TestClient(app, headers={"X-API-Key": KEY})
    app.dependency_overrides.clear()


@pytest.mark.parametrize("path", ["/ask", "/sort-comment"])
def test_ai_needs_the_key(ai_client, path):
    assert ai_client.post(path, json={}, headers={"X-API-Key": "wrong"}).status_code == 401


def test_ask_returns_answer_and_source(ai_client):
    result = ai_client.post("/ask", json=ASK).json()
    assert result["answer"] == "Upload it as a PDF."
    assert result["sources"] == ["Packing list error, What the vendor should do"]


@pytest.mark.parametrize("change", [{"question": "x" * 501}, {"reason": "Made up"}])
def test_bad_question_is_refused(ai_client, change):
    assert ai_client.post("/ask", json=ASK | change).status_code == 422


def test_comment_gets_reason_and_steps(ai_client):
    result = ai_client.post("/sort-comment", json={"comment": "packing list not uploaded"}).json()
    assert result["reason"] == "Packing list error"
    assert "What the vendor should do" in result["steps"]


def test_unclear_comment_gets_no_steps(ai_client):
    result = ai_client.post("/sort-comment", json={"comment": "hello"}).json()
    assert (result["reason"], result["steps"]) == ("Not sure", {})
