# ClearInvoice AI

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

Phase 1 of 8 is done: made-up daily files, the database tables, and a loader that checks every row. The dashboard, chat, RAG and AWS parts are planned and not built yet.

## Run it on Windows

You need Python 3.13 and PostgreSQL. Run these in PowerShell, from the project folder:

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe scripts\make_sample_data.py
    .\.venv\Scripts\python.exe scripts\setup_database.py
    .\.venv\Scripts\python.exe scripts\load_file.py data\sample\invoices_2026-12-30.csv

The last file has three wrong rows on purpose. The loader rejects them and says why.

## Data

All vendors and invoices in this project are made up. This is a personal learning project and has no real company data.
