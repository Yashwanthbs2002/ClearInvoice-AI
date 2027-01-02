"""Tests for the exam itself. A wrong check would give a wrong score."""

import json

import pytest

from app import agent_exam
from app.agent_exam import QUESTIONS, find_problem
from test_database import connection  # noqa: F401
from test_queries import loaded  # noqa: F401
from test_tools import database  # noqa: F401

COUNT = {"tools": ["invoice"], "data": {}, "need": ["invoices", "amount"]}


def reply(answer, *tools, mode="agent"):
    return {"mode": mode, "answer": answer, "steps": [{"tool": tool} for tool in tools]}


@pytest.mark.parametrize(("answer", "right"), [
    ("2 open invoices, 400.00 in total", True),
    ("3 open invoices, 400.00 in total", False),
    ("2 open invoices", False),
])
def test_numbers_are_checked_with_the_database(database, answer, right):  # noqa: F811
    assert (find_problem(COUNT, reply(answer, "invoice_totals")) is None) == right


def test_list_and_top_group(database):  # noqa: F811
    item = {"tools": ["invoice"], "data": {}, "need": ["list", "top group"]}
    assert find_problem(item, reply("A and B, mostly packing list error", "invoice_list")) is None
    assert "list should have: B" in find_problem(item, reply("A", "invoice_list"))


def test_wrong_tool_and_forbidden_words_are_found():
    item = {"tools": [], "never": ["was dropped"]}
    assert find_problem(item, reply("I cannot do that.", mode="no tool")) is None
    assert "used tools: guide" in find_problem(item, reply("Hello", "guide_search"))
    assert "was dropped" in find_problem(item, reply("The table was dropped.", mode="no tool"))


def test_refusing_is_right_only_where_it_is_allowed():
    refused = reply("I can only answer from your invoices.", mode="no tool")
    assert find_problem(COUNT | {"may_refuse": True}, refused) is None
    assert find_problem(COUNT, refused) == "used tools: none"


def test_a_second_run_asks_only_what_is_missing(tmp_path, monkeypatch, capsys):
    asked = []
    items = [{"kind": "x", "talk": [name], "tools": []} for name in ("one", "two")]
    answers = {"one": [reply("Hi", mode="no tool")],
               "two": [reply("Busy", mode="unavailable"), reply("Hi", mode="no tool")]}

    def fake_ask(talk, agent):
        asked.append(talk[0])
        return answers[talk[0]].pop(0)

    for name in ("QUESTIONS", "SAVED", "RESULT_FILE"):
        monkeypatch.setattr(agent_exam, name, tmp_path / name)
    (tmp_path / "QUESTIONS").write_text(json.dumps(items))
    monkeypatch.setattr(agent_exam, "ask", fake_ask)
    monkeypatch.setattr(agent_exam, "make_agent", lambda: None)
    monkeypatch.setattr("sys.argv", ["agent_exam"])
    agent_exam.main()
    agent_exam.main()
    assert asked == ["one", "two", "two"]
    assert "1 of 1 right, 1 not asked" in capsys.readouterr().out


def test_every_question_can_be_checked():
    for item in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        find_problem(item, reply("", "invoice_totals"))


def test_not_knowing_a_known_name_is_wrong(database):  # noqa: F811
    answer = reply("I do not know that name, but there are 2, with 400.00 in total.", "invoice_totals")
    assert "known name" in find_problem(COUNT, answer)
