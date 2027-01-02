# ClearInvoice AI

All tests run on GitHub for every push: [see the newest results](https://github.com/Yashwanthbs2002/ClearInvoice-AI/actions/workflows/tests.yml).

An assistant that shows which vendor invoices are pending or rejected, why, and what to do next.

## Try it

Open [the app](https://clearinvoice-ai.streamlit.app/). It asks for a password, so strangers cannot use up the free AI limit. Please ask me for it. If the app is sleeping, press the button to wake it up. The first start can take a few minutes.

Good first question in the chat: How many bluekite invoices are open?

![The dashboard with the made-up invoices](docs/dashboard.png)

![The chat with an answer and where it comes from](docs/chat.png)

## The problem

Checking a long invoice list by hand every day is slow. For each invoice, someone has to find the status, the reason, and who must act.

## What it does

- Show a daily summary: how many invoices are pending or rejected, and the total amount
- Answer questions such as "show rejected invoices for these vendors"
- Explain the next step for each reason, such as a packing list error

## How it works

- PostgreSQL does all the counting and adding, so totals are never guessed by AI
- RAG finds the right guide for each rejection reason
- A LangChain agent chooses between invoice data and the guides

## How it is online

- Streamlit Community Cloud runs the dashboard and the API as one program
- Neon keeps the PostgreSQL database, and the connection is encrypted
- The online app knows only the password of a database user that can read and not change data
- It answers at most 50 AI questions a day, for all visitors together
- GitHub Actions also builds a Docker image and checks that it starts

## Status

Phases 1 to 7 of 8 are done: made-up daily files, the database, a loader that checks every row, a daily report, an API with a key, a dashboard, a model that sorts rejection comments, answers from the guides with their sources, a chat with a LangChain agent, and an exam for the agent. The agent chooses between fixed invoice queries and the guide search, and its database user can only read. See docs/agent_exam.md for the exam results and docs/safety.md for the limits. The app is online on free plans. AI answers need your own Gemini key: .\.venv\Scripts\python.exe -m app.set_gemini_key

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
