"""Tests for the comment sorter."""

import pytest

from app.comment_sorter import NOT_SURE, read_comments, sort_comment, train


@pytest.fixture(scope="module")
def model():
    return train()


def test_exam_comments_are_not_in_the_training_file():
    training = {comment.lower() for comment in read_comments("train.csv")[0]}
    exam = {comment.lower() for comment in read_comments("test.csv")[0]}
    assert not training & exam


@pytest.mark.parametrize(
    ("comment", "reason"),
    [("packing lst not uploaded", "Packing list error"), ("GST no is not valid", "Tax details wrong")],
)
def test_clear_comments_are_sorted(model, comment, reason):
    assert sort_comment(model, comment)[0] == reason


def test_strange_comment_is_not_guessed(model):
    assert sort_comment(model, "hello")[0] == NOT_SURE


def test_quality_stays_good(model):
    comments, reasons = read_comments("test.csv")
    right = sum(answer == reason for answer, reason in zip(model.predict(comments), reasons))
    assert right / len(reasons) >= 0.8
