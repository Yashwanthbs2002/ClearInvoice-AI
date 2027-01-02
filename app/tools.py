"""The tools the agent can use. Run: python -m app.tools

The agent only picks a tool and fills in its form. It never writes SQL,
and every count and amount comes from the database.
"""

import json
from functools import lru_cache
from typing import Literal

from langchain_core.tools import tool

from app.comment_sorter import KEYWORDS
from app.database import connect
from app.guide_search import GuideSearch
from app.queries import OPEN, find_invoices, make_filters, totals_by

Status = Literal["Pending", "Rejected", "Approved"]
Group = Literal["status", "reason", "category", "vendor_name", "brand"]
Reason = Literal[tuple(KEYWORDS)]
MAX_ROWS = 20

get_search = lru_cache(GuideSearch)


def money(amount):
    return f"{amount:,.2f}"


def check_names(connection, names):
    """Say for each name what it matches, so that the LLM does not have to guess.

    A typing mistake is then not reported as zero invoices.
    """
    found = {}
    for name in names:
        rows = find_invoices(connection, make_filters([name], ("Pending", "Rejected", "Approved")))
        matches = sorted({f"{row['vendor_name']} (brand {row['brand']})" for row in rows})
        found[name] = "known: " + ", ".join(matches) if matches else "not known"
    return {"name_check": found} if found else {}


@tool
def invoice_totals(
    names: list[str] = [], statuses: list[Status] = list(OPEN),
    reasons: list[Reason] = [], group_by: Group = "reason",
) -> dict:
    """Count invoices and add their amounts in the newest daily report.

    names: parts of vendor or brand names. Leave empty for all vendors.
    statuses: Pending and Rejected are the open invoices.
    group_by: how to split the total.
    """
    filters = make_filters(names, statuses, reasons)
    with connect() as connection:
        rows = totals_by(connection, group_by, filters)
        name_check = check_names(connection, names)
    return {
        "invoices": sum(row["invoices"] for row in rows),
        "amount": money(sum(row["amount"] for row in rows)),
        "groups": [row | {"amount": money(row["amount"])} for row in rows],
    } | name_check


@tool
def invoice_list(
    names: list[str] = [], statuses: list[Status] = list(OPEN), reasons: list[Reason] = [],
) -> dict:
    """List single invoices with reason, comment and days waiting, biggest amount first.

    Use it when the user wants to see invoices, not only a count. At most 20 are shown.
    """
    with connect() as connection:
        rows = find_invoices(connection, make_filters(names, statuses, reasons))
        name_check = check_names(connection, names)
    return {
        "invoices": len(rows),
        "shown": [row | {"amount": money(row["amount"])} for row in rows[:MAX_ROWS]],
    } | name_check


@tool
def guide_search(question: str, reason: Reason | None = None) -> list[dict]:
    """Find guide parts that say what a rejection reason means and how to fix or prevent it."""
    return [
        {"source": f"{chunk['reason']}, {chunk['section']}", "text": chunk["text"]}
        for chunk in get_search().find(question, reason=reason)
    ]


TOOLS = [invoice_totals, invoice_list, guide_search]


def main():
    for chosen, form in (
        (invoice_totals, {"names": ["bluekite"]}),
        (guide_search, {"question": "How do we fix it?", "reason": "Packing list error"}),
    ):
        print(f"\nTool: {chosen.name}\nForm: {form}")
        print(json.dumps(chosen.invoke(form), indent=2))


if __name__ == "__main__":
    main()
