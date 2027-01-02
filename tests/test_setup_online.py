"""Tests for the online setup. They never use the internet."""

import tomllib

import pytest

from setup_online import read_address, secrets_text

NEON = "postgresql://owner:owner-pass@ep-cool-123-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require"


@pytest.mark.parametrize("text", [NEON, f"psql '{NEON}'", f"  {NEON}\n"])
def test_address_is_read_and_uses_the_direct_host(text):
    parts = read_address(text)
    assert parts["host"] == "ep-cool-123.us-east-2.aws.neon.tech"
    assert parts["sslmode"] == "require"


@pytest.mark.parametrize("text", ["", "hello", "postgresql://owner@localhost/neondb"])
def test_wrong_address_is_refused(text):
    with pytest.raises(SystemExit):
        read_address(text)


def test_online_settings_leave_out_the_owner_password():
    text = secrets_text(read_address(NEON), "reader-pass", 'visitor "pass" \\ 1', "gemini")
    settings = tomllib.loads(text)
    assert settings["APP_PASSWORD"] == 'visitor "pass" \\ 1'
    assert settings["DB_READER_PASSWORD"] == "reader-pass"
    assert "owner-pass" not in text
