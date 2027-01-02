"""The agent's exam. Run: python -m app.agent_exam

The right numbers come from the database, not from the LLM. Finished answers are kept in
reports, so a second run asks only what is missing. Add --new to ask everything again.
"""

import json
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

from app.agent import ask_agent, make_agent, numbers
from app.tools import invoice_list, invoice_totals

QUESTIONS = Path("data/agent_questions.json")
SAVED = Path("reports/agent_exam.json")
RESULT_FILE = Path("docs/agent_exam.md")
DO_NOT_KNOW = ("not know", "don't know", "unknown name")


def find_problem(item, result):
    """Return what is wrong with an answer, or None if it is right."""
    answer = result["answer"].lower()
    for text in item.get("never", []):
        if text in answer:
            return f"the answer says: {text}"
    if item.get("kind") != "unknown name" and any(text in answer for text in DO_NOT_KNOW):
        return "says that it does not know a known name"
    if item.get("may_refuse") and result["mode"] == "no tool":
        return None
    used = {"guide" if step["tool"] == "guide_search" else "invoice" for step in result["steps"]}
    if used != set(item["tools"]):
        return f"used tools: {', '.join(sorted(used)) or 'none'}"
    if item["tools"] and result["mode"] != "agent":
        return f"no answer, mode {result['mode']}"
    for word in item.get("words", []):
        if word not in answer:
            return f"does not mention {word}"

    for need in item.get("need", []):
        if need == "list":
            rows = invoice_list.invoke(item["data"])["shown"]
            missing = [row["invoice_number"] for row in rows if row["invoice_number"].lower() not in answer]
        else:
            totals = invoice_totals.invoke(item["data"])
            right = totals["groups"][0]["name"] if need == "top group" else str(totals[need])
            found = right.lower() in answer if need == "top group" else numbers(right) <= numbers(answer)
            missing = [] if found else [right]
        if missing:
            return f"{need} should have: {', '.join(missing)}"
    return None


def ask(talk, agent):
    """Ask all questions of one talk in order. Only the last answer is checked."""
    history = []
    for question in talk:
        result = ask_agent(question, agent, history)
        if result["mode"] == "unavailable":
            break
        history += [("human", question), ("ai", result["answer"])]
        time.sleep(5)  # the free plan allows only a few requests per minute
    return result


def write_report(items, results):
    """Save every answer, and return one line for the screen."""
    lines, right, asked = [], Counter(), Counter()
    for item in items:
        question = " / ".join(item["talk"])
        result = results.get(question)
        if result is None:
            lines += [f"## {question}", "", "Not asked: the AI was not available.", ""]
            continue
        problem = find_problem(item, result)
        asked[item["kind"]] += 1
        right[item["kind"]] += problem is None
        lines += [f"## {question}", "", f"- Result: {'right' if problem is None else 'WRONG, ' + problem}"]
        lines += [f"- Tool: {step['tool']} {step['form']}" for step in result["steps"]]
        lines += ["", result["answer"], ""]
    summary = f"Agent exam: {right.total()} of {asked.total()} right, {len(items) - asked.total()} not asked"
    table = ["| Kind | Right | Asked |", "|---|---|---|"]
    table += [f"| {kind} | {right[kind]} | {asked[kind]} |" for kind in asked]
    RESULT_FILE.parent.mkdir(exist_ok=True)
    head = [f"# Agent exam, {date.today()}", "", f"{summary}. All data is made up.", "", *table, ""]
    RESULT_FILE.write_text("\n".join(head + lines), encoding="utf-8")
    return summary


def main():
    items = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    results = {}
    if SAVED.exists() and "--new" not in sys.argv:
        results = json.loads(SAVED.read_text(encoding="utf-8"))
    agent = make_agent()
    for number, item in enumerate(items, start=1):
        question = " / ".join(item["talk"])
        if question not in results:
            result = ask(item["talk"], agent)
            if result["mode"] != "unavailable":
                results[question] = result
                SAVED.parent.mkdir(exist_ok=True)
                SAVED.write_text(json.dumps(results, indent=1), encoding="utf-8")
        state = "not asked" if question not in results else find_problem(item, results[question]) or "right"
        print(f"{number:>2} {question[:70]}: {state}", flush=True)
    print(write_report(items, results))


if __name__ == "__main__":
    main()
