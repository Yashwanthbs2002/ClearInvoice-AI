"""The start of the app. Streamlit runs this file before every page."""

import sqlite3
import sys

if sqlite3.sqlite_version_info < (3, 35):  # Streamlit Cloud has an old one, and ChromaDB refuses it
    import pysqlite3

    sys.modules["sqlite3"] = pysqlite3

import streamlit as st

from app.front_door import DoorSettings, ask_password, start_api

st.secrets.load_if_toml_exists()  # online, the settings come from Streamlit's own secrets page
settings = DoorSettings()
ask_password(settings)
if settings.run_api:
    start_api()

st.navigation([
    st.Page("app/dashboard.py", title="Dashboard", default=True),
    st.Page("app/pages/0_Chat.py", title="Chat"),
    st.Page("app/pages/1_Assistant.py", title="Assistant"),
]).run()
