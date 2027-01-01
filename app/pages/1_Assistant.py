"""The assistant page: ask about the guides, or sort a comment."""

import streamlit as st

from app.api_client import send_to_api

REASONS = ["Packing list error", "PO mismatch", "Quantity mismatch",
           "Price difference", "Tax details wrong", "Goods receipt missing"]
ALL = "All reasons"

st.set_page_config(page_title="Assistant", layout="wide")
st.title("Assistant")

st.subheader("Ask about a rejection")
with st.form("ask"):
    question = st.text_input("Your question", max_chars=500)
    reason = st.selectbox("Reason, if you know it", [ALL, *REASONS])
    asked = st.form_submit_button("Ask")
if asked and len(question.strip()) >= 3:
    with st.spinner("Reading the guides..."):
        result = send_to_api("/ask", {
            "question": question.strip(), "reason": None if reason == ALL else reason,
        })
    st.text(result["answer"])
    if result["mode"] == "guide only":
        st.warning("The AI is not available now, so this is the closest guide part. It may not answer your question.")
    for source in result["sources"]:
        st.caption(f"Source: {source}")
elif asked:
    st.info("Please write a question first.")

st.subheader("Sort a rejection comment")
with st.form("sort"):
    comment = st.text_input("Comment from the portal", max_chars=500)
    sorted_now = st.form_submit_button("Find the reason")
if sorted_now and len(comment.strip()) >= 2:
    result = send_to_api("/sort-comment", {"comment": comment.strip()})
    st.metric("Reason", result["reason"], f"confidence {result['confidence']:.0%}",
              delta_color="off", delta_arrow="off")
    if not result["steps"]:
        st.info("The model is not confident, so a person should read this comment.")
    for heading, text in result["steps"].items():
        st.markdown(f"**{heading}**")
        st.write(text)
elif sorted_now:
    st.info("Please write a comment first.")
