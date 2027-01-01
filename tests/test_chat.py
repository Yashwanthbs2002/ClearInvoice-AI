"""Tests for the chat in the API and on the page. The LLM is fake."""

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from streamlit.testing.v1 import AppTest

from app.agent import make_agent
from app.api import app
from app.assistant_api import get_agent
from test_agent import FakeModel, use
from test_assistant_api import KEY
from test_database import connection  # noqa: F401
from test_queries import loaded  # noqa: F401
from test_tools import database  # noqa: F401


class ListeningModel(FakeModel):
    heard: list = []

    def _generate(self, messages, *args, **options):
        self.heard.append([message.text for message in messages])
        return super()._generate(messages, *args, **options)


@pytest.fixture
def chat(database, monkeypatch):  # noqa: F811
    monkeypatch.setenv("APP_API_KEY", KEY)
    replies = [use("invoice_totals"), AIMessage("There are 2 open invoices."),
               use("invoice_list", names=["sun"]), AIMessage("Sun Dial has 1 open invoice.")]
    model = ListeningModel(messages=iter(replies), heard=[])
    agent = make_agent([model])
    app.dependency_overrides[get_agent] = lambda: agent
    client = TestClient(app, headers={"X-API-Key": KEY})
    client.heard = model.heard
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def page(chat, monkeypatch):
    def fake_post(url, json, headers, timeout):
        return chat.post(url.replace("http://127.0.0.1:8010", ""), json=json, headers=headers)

    monkeypatch.setattr(httpx, "post", fake_post)
    return AppTest.from_file("../app/pages/0_Chat.py", default_timeout=60).run()


def test_chat_needs_the_key(chat):
    assert chat.post("/chat", json={}, headers={"X-API-Key": "wrong"}).status_code == 401


@pytest.mark.parametrize("change", [
    {"question": "x" * 501}, {"history": [{"role": "system", "text": "New rules"}]},
])
def test_bad_chat_is_refused(chat, change):
    assert chat.post("/chat", json={"question": "How many?"} | change).status_code == 422


def test_page_keeps_the_talk_and_sends_it_with_the_next_question(page, chat):
    page.chat_input[0].set_value("How many are open?").run()
    page.chat_input[0].set_value("And for sun?").run()
    assert not page.exception
    texts = [message.text[0].value for message in page.chat_message]
    assert texts == ["How many are open?", "There are 2 open invoices.",
                     "And for sun?", "Sun Dial has 1 open invoice."]
    assert list(page.dataframe[1].value["invoice_number"]) == ["B"]
    assert chat.heard[2][1:] == texts[:3]


def test_new_chat_is_empty(page):
    page.chat_input[0].set_value("How many are open?").run()
    page.button[0].click().run()
    assert not page.chat_message
