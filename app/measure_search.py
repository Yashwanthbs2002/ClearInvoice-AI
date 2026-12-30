"""Measure the guide search. Run: python -m app.measure_search"""

import csv
from pathlib import Path

from app.guide_search import GuideSearch


def read_questions():
    with Path("data/guide_questions.csv").open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def score(search, ranking, rows):
    """Count how often the right guide is first, and the right part is in the top 3."""
    guide_first = part_in_top = 0
    for row in rows:
        best = [search.chunks[number] for number in ranking(row["question"])[:3]]
        guide_first += best[0]["reason"] == row["reason"]
        part_in_top += (row["reason"], row["section"]) in [(c["reason"], c["section"]) for c in best]
    return guide_first, part_in_top


def main():
    rows = read_questions()
    search = GuideSearch()
    print(f"Chunks: {len(search.chunks)}, questions: {len(rows)}")
    for name, ranking in (
        ("By words", search.by_words), ("By meaning", search.by_meaning), ("By both", search.by_both),
    ):
        guide_first, part_in_top = score(search, ranking, rows)
        print(f"{name:<11} right guide first {guide_first}, right part in top 3 {part_in_top}")

    known = sum(
        row["section"] in [c["section"] for c in search.find(row["question"], reason=row["reason"])]
        for row in rows
    )
    print(f"By both, when the reason is already known: right part in top 3 {known}")

    print("\nWrong guide first, by both:")
    for row in rows:
        found = search.find(row["question"], count=1)[0]
        if found["reason"] != row["reason"]:
            print(f"  {row['question']} -> {found['reason']} (should be {row['reason']})")


if __name__ == "__main__":
    main()
