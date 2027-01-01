"""The dashboard. It gets everything from the API and never touches the database."""

import pandas as pd
import streamlit as st

from app.api_client import ask_api

GROUP_NAMES = {"Reason": "reason", "Category": "category", "Vendor": "vendor_name", "Status": "status"}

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
