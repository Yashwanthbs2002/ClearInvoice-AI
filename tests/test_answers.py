"""Tests for the answers. A fake LLM is used, so they need no key and cost nothing."""

import pytest

from app.answers import AI_IS_DOWN, NO_ANSWER, Draft, answer_question
from app.guide_search import GuideSearch

QUESTION = "What should the vendor do about a packing list error?"


class FakeLlm:
    def __init__(self, result):
        self.result = result

    def invoke(self, prompt):
        self.prompt = prompt
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.fixture(scope="module")
def search():
    return GuideSearch()


def test_good_answer_shows_its_source(search):
    llm = FakeLlm(Draft(can_answer=True, answer="Upload it as a PDF.", sources=[1, 1]))
    result = answer_question(QUESTION, search, llm)
    assert result["mode"] == "llm"
    assert result["sources"] == ["Packing list error, What the vendor should do"]
    assert "Upload it in the vendor portal as a PDF" in llm.prompt[0][1]


@pytest.mark.parametrize("draft", [
    Draft(can_answer=False, answer="", sources=[]),
    Draft(can_answer=True, answer="Trust me.", sources=[]),
    Draft(can_answer=True, answer="Trust me.", sources=[99]),
])
def test_answer_without_a_real_source_is_not_shown(search, draft):
    assert answer_question(QUESTION, search, FakeLlm(draft))["answer"] == NO_ANSWER


def test_guide_is_shown_when_the_llm_fails(search):
    result = answer_question(QUESTION, search, FakeLlm(TimeoutError()))
    assert result["mode"] == "guide only"
    assert "PDF" in result["answer"]


@pytest.mark.parametrize("question", [
    "What is the salary of a warehouse manager?",
    "How do I connect to the office wifi?",
])
def test_unrelated_guide_is_not_shown_when_the_llm_fails(search, question):
    result = answer_question(question, search, FakeLlm(TimeoutError()))
    assert result == {"mode": "unavailable", "answer": AI_IS_DOWN, "sources": []}
