"""Tests for the assistant page. The API and the LLM are replaced by test versions."""

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from test_assistant_api import ai_client  # noqa: F401


@pytest.fixture
def page(ai_client, monkeypatch):  # noqa: F811
    def fake_post(url, json, headers, timeout):
        return ai_client.post(url.replace("http://127.0.0.1:8010", ""), json=json, headers=headers)

    monkeypatch.setattr(httpx, "post", fake_post)
    return AppTest.from_file("../app/pages/1_Assistant.py", default_timeout=60).run()


def test_question_shows_answer_and_source(page):
    page.text_input[0].set_value("What about a missing packing list?")
    page.button[0].click().run()
    assert not page.exception
    assert page.text[0].value == "Upload it as a PDF."
    assert page.caption[0].value.startswith("Source: Packing list error")


def test_comment_shows_reason(page):
    page.text_input[1].set_value("packing list not uploaded")
    page.button[1].click().run()
    assert page.metric[0].value == "Packing list error"


def test_empty_question_is_not_sent(page):
    page.button[0].click().run()
    assert page.info[0].value == "Please write a question first."
