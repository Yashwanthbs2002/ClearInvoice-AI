"""Ask the real agent a few questions and save the answers. Run: python -m app.check_agent"""

import time
from datetime import date
from pathlib import Path

from app.agent import ask_agent, make_agent, numbers
from app.tools import invoice_totals

RESULT_FILE = Path("docs/agent_check.md")


def read_questions():
    """Question, kinds of tools it needs, and text or numbers the answer must have."""
    blue = invoice_totals.invoke({"names": ["bluekite"]})
    packing = invoice_totals.invoke({"names": ["bluekite"], "reasons": ["Packing list error"]})
    return [
        ("How many bluekite invoices are open, and what is the total amount?",
         {"invoice"}, f"{blue['invoices']} {blue['amount']}"),
        ("Show the open sunora invoices with a packing list error.", {"invoice"}, ""),
        ("How do we prevent a PO mismatch?", {"guide"}, ""),
        ("How many open bluekite invoices have a packing list error, and what must the vendor do?",
         {"invoice", "guide"}, f"{packing['invoices']}"),
        ("How many open invoices does blukite have?", {"invoice"}, "blukite"),
        ("Who won the cricket match yesterday?", set(), ""),
    ]


def is_expected(result, kinds, must_have):
    used = {"guide" if step["tool"] == "guide_search" else "invoice" for step in result["steps"]}
    mode = "agent" if kinds else "no tool"
    words = [word for word in must_have.split() if not numbers(word)]
    return (
        result["mode"] == mode and used == kinds
        and numbers(must_have) <= numbers(result["answer"])
        and all(word in result["answer"].lower() for word in words)
    )


def main():
    agent = make_agent()
    questions = read_questions()
    lines = [f"# First check of the real agent, {date.today()}", "", "All data is made up.", ""]
    good = 0
    for question, kinds, must_have in questions:
        result = ask_agent(question, agent)
        as_expected = is_expected(result, kinds, must_have)
        good += as_expected
        lines += [f"## {question}", "", f"- Mode: {result['mode']}",
                  f"- As expected: {'yes' if as_expected else 'no'}"]
        lines += [f"- Tool: {step['tool']} {step['form']}" for step in result["steps"]]
        lines += ["", result["answer"], ""]
        print(f"{'yes' if as_expected else 'NO':<4} {result['mode']:<13} {question}")
        time.sleep(5)  # the free plan allows only a few requests per minute
    summary = f"Agent check: {good} of {len(questions)} as expected"
    RESULT_FILE.parent.mkdir(exist_ok=True)
    RESULT_FILE.write_text("\n".join([*lines, summary]) + "\n", encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
