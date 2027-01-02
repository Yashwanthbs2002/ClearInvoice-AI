"""Tests for the password page."""

import pytest
from streamlit.testing.v1 import AppTest

PASSWORD = "a-long-test-password"


@pytest.fixture
def open_app(monkeypatch):
    def run(password="", local="no"):
        monkeypatch.setenv("APP_PASSWORD", password)
        monkeypatch.setenv("LOCAL_ONLY", local)
        monkeypatch.setenv("RUN_API", "no")
        monkeypatch.setenv("APP_API_KEY", "a-test-key-that-is-long-enough")
        monkeypatch.setattr("app.api_client.API_URL", "http://127.0.0.1:9")  # no API is needed here
        return AppTest.from_file("../streamlit_app.py", default_timeout=60).run()
    return run


def shows_dashboard(page):
    return any("Vendor or brand" in box.label for box in page.text_input)


@pytest.mark.parametrize("password", ["", "short"])
def test_app_without_a_good_password_stays_closed(open_app, password):
    page = open_app(password)
    assert "closed" in page.error[0].value
    assert not page.text_input


def test_only_the_right_password_opens_the_app(open_app):
    page = open_app(PASSWORD)
    assert not shows_dashboard(page)
    page.text_input[0].set_value("wrong")
    page.button[0].click().run()
    assert page.error[0].value == "Wrong password."
    page.text_input[0].set_value(PASSWORD)
    page.button[0].click().run()
    assert shows_dashboard(page)


def test_own_computer_needs_no_password(open_app):
    assert shows_dashboard(open_app(local="yes"))
