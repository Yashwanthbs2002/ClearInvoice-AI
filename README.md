# ClearInvoice AI

All tests run on GitHub for every push: [see the newest results](https://github.com/Yashwanthbs2002/ClearInvoice-AI/actions/workflows/tests.yml).

An assistant that shows which vendor invoices are pending or rejected, why, and what to do next.

## The problem

Checking a long invoice list by hand every day is slow. For each invoice, someone has to find the status, the reason, and who must act.

## What it will do

- Show a daily summary: how many invoices are pending or rejected, and the total amount
- Answer questions such as "show rejected invoices for these vendors"
- Explain the next step for each reason, such as a packing list error

## How it will work

- PostgreSQL does all the counting and adding, so totals are never guessed by AI
- RAG finds the right guide for each rejection reason
- A LangChain agent chooses between invoice data and the guides

## Status

Phases 1 to 6 of 8 are done: made-up daily files, the database, a loader that checks every row, a daily report, an API with a key, a dashboard, a model that sorts rejection comments, answers from the guides with their sources, a chat with a LangChain agent, and an exam for the agent. The agent chooses between fixed invoice queries and the guide search, and its database user can only read. See docs/agent_exam.md for the exam results and docs/safety.md for the limits. Phase 7 puts the app online for free with Streamlit Community Cloud and Neon. It is not online yet, and it does not use AWS. AI answers need your own Gemini key: .\.venv\Scripts\python.exe -m app.set_gemini_key

## Run it on Windows

You need Python 3.13 and PostgreSQL. Run these in PowerShell, from the project folder:

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe scripts\make_sample_data.py
    .\.venv\Scripts\python.exe scripts\setup_database.py
    .\.venv\Scripts\python.exe scripts\daily_update.py

Then start the dashboard with: powershell -ExecutionPolicy Bypass -File start.ps1

The daily_update.py command loads every new daily file and saves a report in the reports folder. The newest sample file has three wrong rows on purpose, and the loader rejects them. To run the tests, use .\.venv\Scripts\python.exe -m pytest

## Data

All vendors and invoices in this project are made up. This is a personal learning project and has no real company data.
