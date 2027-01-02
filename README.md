# ClearInvoice AI

[![tests](https://github.com/Yashwanthbs2002/ClearInvoice-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/Yashwanthbs2002/ClearInvoice-AI/actions/workflows/tests.yml)

Ask in plain English which vendor invoices are pending or rejected, why, and how to fix them. The database does the counting, and code checks the numbers in every AI answer.

**[Open the app](https://clearinvoice-ai.streamlit.app/)** (please ask me for the password)

This is a personal learning project. All vendors and invoices are made up, and no company uses it.

![The chat with an answer and where it comes from](docs/chat.png)

## The problem

Checking a long invoice list by hand every day is slow. For each invoice, someone has to find the status, the reason, and who must act.

## What it does

- **Dashboard:** open invoices by vendor, status and reason, with counts and amounts
- **Chat:** an agent answers questions such as "How many bluekite invoices are open, and how do we fix them?" and shows where each answer comes from
- **Assistant:** answers from the guides with their sources, and sorts a rejection comment into one of six reasons
- **Daily update:** a script loads the new daily files, refuses wrong rows, and writes a report of what changed

![The dashboard with the made-up invoices](docs/dashboard.png)

## How it works

```mermaid
flowchart TD
    user([User]) --> pages[Streamlit pages with a password]
    pages --> api[FastAPI with a key and a daily limit]
    api --> sorter[Comment sorter: scikit-learn]
    api --> agent[LangChain agent with Gemini]
    api -->|dashboard| sql[Fixed SQL queries, read only]
    agent -->|counts and lists| sql
    agent -->|how to fix it| search[Guide search: ChromaDB and TF-IDF]
    sql --> db[(PostgreSQL)]
    files[Daily CSV files] --> loader[Loader that checks every row]
    loader --> db
```

## Why it is built this way

| Choice | Reason |
|---|---|
| The LLM never writes SQL | It picks one of three tools and fills in a form, so only queries with tests can run |
| Code checks the numbers in every answer | If a number is not in the tool results or the question, the answer is not shown |
| Search by words and by meaning together | Together they found the right guide more often than each one alone |
| The app's database user can only read | Nobody can change an invoice through the app |
| Three Gemini models | If one is overloaded, the next one answers |

## Results

| Part | Result | Compared with |
|---|---|---|
| Comment sorter, 48 new comments | 43 right when it must always answer | Keyword rules: 26 right |
| Guide search, 30 questions | Right guide first 27 times | Words alone: 26, meaning alone: 25 |
| Agent, 27 questions with the real Gemini | 27 right in the last run | First run with the strict rules: 23 of 25 |

These tests are small, and they were written for this project, so real use could score lower. See [the exam](docs/agent_exam.md) and [the safety rules and limits](docs/safety.md).

## How it is online

Streamlit Community Cloud runs the pages and the API as one program, and Neon keeps the PostgreSQL database. Both are free plans, so the app sleeps when nobody uses it, and the first start can take a few minutes. The online data is a fixed sample of 10 days. GitHub Actions runs 109 tests for every push. It also builds a Docker image and checks that it starts.

## Run it on Windows

You need Python 3.13, PostgreSQL, and your own Gemini key for the AI answers. Run these in PowerShell, from the project folder:

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe scripts\setup_database.py
    .\.venv\Scripts\python.exe scripts\daily_update.py
    .\.venv\Scripts\python.exe -m app.set_gemini_key
    powershell -ExecutionPolicy Bypass -File start.ps1

To run the tests: `.\.venv\Scripts\python.exe -m pytest`

## Folders

| Folder | What is in it |
|---|---|
| app | API, agent, tools, search, comment sorter and pages |
| scripts | Database setup, file loader and daily update |
| sql | Tables and the query for daily changes |
| guides | One guide for each rejection reason |
| data | Made-up invoices, comments and test questions |
| tests | 109 automatic tests |
| docs | Exam results, safety rules and pictures |
