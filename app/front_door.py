"""What happens before a page is shown: start the API if needed, and ask for the password."""

import secrets
import time
from threading import Thread

import httpx
import streamlit as st
from pydantic_settings import BaseSettings, SettingsConfigDict

API_HEALTH = "http://127.0.0.1:8010/health"


class DoorSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    app_password: str = ""
    local_only: bool = False  # start.ps1 sets this, because only this computer can open the app then
    run_api: bool = False  # Streamlit Cloud starts only one program, so the API runs inside it


def api_answers():
    try:
        return httpx.get(API_HEALTH, timeout=2).status_code == 200
    except httpx.RequestError:
        return False


@st.cache_resource(show_spinner="Starting the app. This can take a minute.")
def start_api():
    """Run the API in the background. It listens only inside this computer."""
    if api_answers():
        return
    import uvicorn

    from app.api import app

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8010, log_level="warning"))
    Thread(target=server.run, daemon=True).start()
    for _ in range(60):
        if api_answers():
            return
        time.sleep(0.5)
    raise RuntimeError("The API did not start")


def ask_password(settings):
    """Stop here until the visitor gives the right password."""
    if settings.local_only or st.session_state.get("signed_in"):
        return
    st.title("ClearInvoice AI")
    if len(settings.app_password) < 12:
        st.error("This app is closed. Set APP_PASSWORD with at least 12 characters.")
        st.stop()
    with st.form("password"):
        typed = st.text_input("Password", type="password", max_chars=200)
        sent = st.form_submit_button("Open")
    if sent:
        if secrets.compare_digest(typed.encode(), settings.app_password.encode()):
            st.session_state["signed_in"] = True
            st.rerun()
        time.sleep(1)  # makes guessing slow
        st.error("Wrong password.")
    st.caption("This is a learning project. All vendors and invoices are made up.")
    st.stop()
