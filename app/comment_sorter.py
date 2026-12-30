"""Sort a rejection comment into one of the known reasons."""

import csv
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

DATA_FOLDER = Path("data/comments")
NOT_SURE = "Not sure"
MIN_CONFIDENCE = 0.40  # chosen with the training comments only, see measure_sorter.py

KEYWORDS = {
    "Packing list error": ["packing", "carton"],
    "PO mismatch": ["po ", "purchase order"],
    "Quantity mismatch": ["quantity", "qty", "units", "short"],
    "Price difference": ["price", "rate", "cost", "discount"],
    "Tax details wrong": ["gst", "tax", "hsn"],
    "Goods receipt missing": ["grn", "receipt", "warehouse"],
}


def read_comments(file_name):
    with (DATA_FOLDER / file_name).open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    return [row["comment"] for row in rows], [row["reason"] for row in rows]


def sort_by_keywords(comment):
    """The simple way: the first reason with a matching word wins."""
    text = comment.lower() + " "
    for reason, words in KEYWORDS.items():
        if any(word in text for word in words):
            return reason
    return NOT_SURE


def new_model():
    # Pieces of 2 to 5 letters still match when a word is misspelled or shortened.
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
        LogisticRegression(alpha=0.1, max_iter=1000),
    )


def train():
    comments, reasons = read_comments("train.csv")
    return new_model().fit(comments, reasons)


def sort_comment(model, comment):
    """Return the reason and the confidence, or 'Not sure' when confidence is low."""
    chances = model.predict_proba([comment])[0]
    best = chances.argmax()
    reason = model.classes_[best] if chances[best] >= MIN_CONFIDENCE else NOT_SURE
    return str(reason), float(chances[best])
