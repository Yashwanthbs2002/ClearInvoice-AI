"""Tests for the guides and the guide search."""

import pytest

from app.comment_sorter import KEYWORDS
from app.guide_search import GuideSearch, read_chunks
from app.measure_search import read_questions, score


@pytest.fixture(scope="module")
def search():
    return GuideSearch()


def test_every_reason_has_a_complete_guide():
    chunks = read_chunks()
    assert {chunk["reason"] for chunk in chunks} == set(KEYWORDS)
    assert len(chunks) == 24
    assert all(chunk["text"] for chunk in chunks)


def test_known_reason_limits_the_search(search):
    found = search.find("what should the vendor do?", reason="PO mismatch")
    assert len(found) == 3
    assert {chunk["reason"] for chunk in found} == {"PO mismatch"}


def test_search_quality_stays_good(search):
    rows = read_questions()
    guide_first, part_in_top = score(search, search.by_both, rows)
    assert guide_first / len(rows) >= 0.8
    assert part_in_top / len(rows) >= 0.8
