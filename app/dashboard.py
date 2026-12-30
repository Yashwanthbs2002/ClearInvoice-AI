"""The dashboard. It gets everything from the API and never touches the database."""

import os

import httpx
import pandas as pd
import streamlit as st
from pydantic_settings import BaseSettings, SettingsConfigDict

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8010")
GROUP_NAMES = {"Reason": "reason", "Category": "category", "Vendor": "vendor_name", "Status": "status"}


class DashboardSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    app_api_key: str


def ask_api(path, params):
    """Return the API answer, or stop the page with a clear message."""
    headers = {"X-API-Key": DashboardSettings().app_api_key}
    try:
        response = httpx.get(API_URL + path, params=params, headers=headers, timeout=10)
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        st.error(f"The API answered with error {error.response.status_code}.")
        st.stop()
    except httpx.RequestError:
        st.error("The API is not running. Start the app with start.ps1.")
        st.stop()
    return response.json()


st.set_page_config(page_title="ClearInvoice AI", layout="wide")
st.title("ClearInvoice AI")

text = st.text_input("Vendor or brand names, with commas between them", placeholder="bluekite, sunora")
statuses = st.multiselect("Status", ["Pending", "Rejected", "Approved"], default=["Pending", "Rejected"])
group = st.radio("Show totals by", list(GROUP_NAMES), horizontal=True)

if not statuses:
    st.info("Choose at least one status.")
    st.stop()

params = {"name": [name.strip() for name in text.split(",") if name.strip()], "status": statuses}
summary = ask_api("/summary", params | {"group_by": GROUP_NAMES[group]})
rows = ask_api("/invoices", params)

st.caption(f"Report date: {summary['report_date']}. All vendors and invoices are made up.")
left, right = st.columns(2)
left.metric("Invoices", summary["invoices"])
right.metric("Total amount", f"{float(summary['amount']):,.2f}")

if not rows:
    st.info("No invoices match. Check the spelling, or use a shorter part of the name.")
    st.stop()

totals = pd.DataFrame(summary["groups"])
totals["name"] = totals["name"].fillna("No reason (approved)")
totals["amount"] = totals["amount"].astype(float)
st.subheader(f"Amount by {group.lower()}")
st.bar_chart(totals, x="name", y="amount", x_label="", y_label="Amount", horizontal=True, sort="-amount")

st.subheader("Invoices")
table = pd.DataFrame(rows)
table["amount"] = table["amount"].astype(float)
table.columns = [column.replace("_", " ").capitalize() for column in table.columns]
st.dataframe(table, hide_index=True, column_config={"Amount": st.column_config.NumberColumn(format="%.2f")})
