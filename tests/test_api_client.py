"""Test for the help texts that the screens show when the API has a problem."""

import httpx
import pytest
from streamlit.testing.v1 import AppTest

KEY = "a-test-key-that-is-long-enough"


@pytest.mark.parametrize(("code", "help_text"), [
    (404, "older version"), (503, "database is not running"), (500, "error 500"),
])
def test_error_tells_the_user_what_to_do(monkeypatch, code, help_text):
    def broken_api(url, **options):
        return httpx.Response(code, request=httpx.Request("GET", url))

    monkeypatch.setenv("APP_API_KEY", KEY)
    monkeypatch.setattr(httpx, "get", broken_api)
    page = AppTest.from_file("../app/dashboard.py", default_timeout=60).run()
    assert help_text in page.error[0].value
