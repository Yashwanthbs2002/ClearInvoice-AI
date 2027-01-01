"""The chat page: one place to ask about invoices and about the guides."""

import json

import pandas as pd
import streamlit as st

from app.api_client import send_to_api

TOOL_NAMES = {
    "invoice_totals": "Invoice totals from the database",
    "invoice_list": "Invoice list from the database",
    "guide_search": "Search in the guides",
}


def show_step(step):
    """Show what one tool was asked, and what it returned."""
    result = json.loads(step["result"])
    form = ", ".join(f"{name}: {value}" for name, value in step["form"].items())
    st.text(f"{TOOL_NAMES[step['tool']]}\n{form}")
    if step["tool"] == "guide_search":
        for part in result:
            st.caption(f"Guide part: {part['source']}")
        return
    rows = result["groups"] if step["tool"] == "invoice_totals" else result["shown"]
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True)


def show(message):
    with st.chat_message("user" if message["role"] == "human" else "assistant"):
        st.text(message["text"])  # plain text, so links or pictures in an answer are not opened
        if message.get("steps"):
            with st.expander("Where this comes from", expanded=message["mode"] == "wrong number"):
                for step in message["steps"]:
                    show_step(step)


st.set_page_config(page_title="Chat", layout="wide")
st.title("Chat")
st.caption("Ask about open invoices, or how to fix a rejection. All vendors and invoices are made up.")
messages = st.session_state.setdefault("messages", [])

if messages and st.button("New chat"):
    messages.clear()
    st.rerun()
for message in messages:
    show(message)

question = st.chat_input("How many bluekite invoices are open?", max_chars=500)
if question and len(question.strip()) >= 2:
    history = [{"role": m["role"], "text": m["text"][:2000]} for m in messages[-6:]]
    asked = {"role": "human", "text": question.strip()}
    show(asked)
    with st.spinner("Looking in the data..."):
        result = send_to_api("/chat", {"question": asked["text"], "history": history})
    answer = {"role": "ai", "text": result["answer"], "mode": result["mode"], "steps": result["steps"]}
    messages.extend([asked, answer])
    st.rerun()
