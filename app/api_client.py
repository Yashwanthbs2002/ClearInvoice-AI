"""How the screens talk to the API."""

import os

import httpx
import streamlit as st
from pydantic_settings import BaseSettings, SettingsConfigDict

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8010")
HELP = {
    404: "The API is an older version. Press Ctrl+C in the app's terminal, then run start.ps1 again.",
    429: "Today's AI questions are used up. Please try again tomorrow.",
    503: "The database is not running, or the Gemini key is missing.",
}


class ClientSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    app_api_key: str


def finish(call, path, **options):
    """Return the API answer, or stop the page with a clear message."""
    headers = {"X-API-Key": ClientSettings().app_api_key}
    try:
        response = call(API_URL + path, headers=headers, **options)
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        code = error.response.status_code
        st.error(HELP.get(code, f"The API answered with error {code}."))
        st.stop()
    except httpx.TimeoutException:
        st.error("The answer took too long. Please try again.")
        st.stop()
    except httpx.RequestError:
        st.error("The API is not running. Start the app with start.ps1.")
        st.stop()
    return response.json()


def ask_api(path, params):
    return finish(httpx.get, path, params=params, timeout=10)


def send_to_api(path, body):
    return finish(httpx.post, path, json=body, timeout=150)  # an LLM can be slow
