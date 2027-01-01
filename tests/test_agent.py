"""Tests for the agent. A fake LLM plays fixed messages, so they cost nothing."""

import psycopg
import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app import tools
from app.agent import AI_IS_DOWN, NO_TOOL, ask_agent, make_agent, numbers
from test_database import connection  # noqa: F401
from test_queries import loaded  # noqa: F401
from test_tools import database  # noqa: F401


class FakeModel(GenericFakeChatModel):
    def bind_tools(self, tools, **options):
        return self


class BrokenModel(FakeModel):
    def _generate(self, *args, **options):
        raise TimeoutError


def use(tool, **form):
    return AIMessage("", tool_calls=[{"name": tool, "args": form, "id": tool}])


def ask(*messages, model=FakeModel):
    return ask_agent("How many invoices are open?", make_agent([model(messages=iter(messages))]))


def test_agent_uses_both_tools(database):  # noqa: F811
    result = ask(
        use("invoice_totals", names=["sun"]), use("guide_search", question="How to fix a packing list?"),
        AIMessage("There is 1 open invoice, 300.00 in total. Upload the packing list as a PDF."),
    )
    assert result["mode"] == "agent"
    assert [step["tool"] for step in result["steps"]] == ["invoice_totals", "guide_search"]


def test_invented_number_is_not_shown(database):  # noqa: F811
    result = ask(use("invoice_totals"), AIMessage("There are 57 open invoices."))
    assert result["mode"] == "wrong number"
    assert "57" not in result["answer"]


def test_answer_without_a_tool_is_not_shown():
    assert ask(AIMessage("The tax rate is always the same."))["answer"] == NO_TOOL


def test_wrong_form_goes_back_to_the_llm(database):  # noqa: F811
    result = ask(use("invoice_totals", statuses=["Lost"]), AIMessage("Sorry, I cannot find that."))
    assert result["answer"] == NO_TOOL


def test_second_model_answers_when_the_first_fails(database):  # noqa: F811
    good = FakeModel(messages=iter([use("invoice_totals"), AIMessage("There are 2 open invoices.")]))
    result = ask_agent("How many?", make_agent([BrokenModel(messages=iter([])), good]))
    assert result["answer"] == "There are 2 open invoices."


def test_all_models_down():
    assert ask(model=BrokenModel)["answer"] == AI_IS_DOWN


def test_database_problem_is_not_called_an_ai_problem(monkeypatch):
    def broken():
        raise psycopg.OperationalError

    monkeypatch.setattr(tools, "connect", broken)
    with pytest.raises(psycopg.OperationalError):
        ask(use("invoice_totals"))


def test_numbers_are_compared_by_value():
    assert numbers("1. Total 2,077,300.00\n2) 14 invoices.") == numbers("2077300 and 14")
