"""Measure how well comments are sorted. Run: python -m app.measure_sorter"""

from sklearn.model_selection import StratifiedKFold, cross_val_predict

from app.comment_sorter import (
    MIN_CONFIDENCE, NOT_SURE, new_model, read_comments, sort_by_keywords, sort_comment, train,
)


def count_right(answers, reasons):
    return sum(answer == reason for answer, reason in zip(answers, reasons))


def main():
    # Practice exam: each training comment is judged by a model that never saw it.
    comments, reasons = read_comments("train.csv")
    folds = StratifiedKFold(5, shuffle=True, random_state=42)
    chances = cross_val_predict(new_model(), comments, reasons, cv=folds, method="predict_proba")
    names = sorted(set(reasons))
    print("Confidence limit, checked on training comments:")
    for limit in (0.0, 0.3, 0.4, 0.5, 0.6):
        kept = [(names[row.argmax()], reason) for row, reason in zip(chances, reasons) if row.max() >= limit]
        right = sum(answer == reason for answer, reason in kept)
        print(f"  {limit:.1f}: answers {len(kept)} of {len(reasons)}, {right / len(kept):.0%} of answers right")

    # Final exam: new comments that were not used for any choice above.
    comments, reasons = read_comments("test.csv")
    model = train()
    keyword_answers = [sort_by_keywords(comment) for comment in comments]
    first_choice = [str(answer) for answer in model.predict(comments)]
    careful = [sort_comment(model, comment)[0] for comment in comments]
    answered = [(a, r) for a, r in zip(careful, reasons) if a != NOT_SURE]

    print(f"\nNew comments: {len(comments)}")
    print(f"Keyword rules: {count_right(keyword_answers, reasons)} right")
    print(f"Model, always answering: {count_right(first_choice, reasons)} right")
    print(f"Model with limit {MIN_CONFIDENCE}: answers {len(answered)}, "
          f"{sum(a == r for a, r in answered)} right, {len(comments) - len(answered)} not sure")
    print("\nMistakes of the model:")
    for comment, answer, reason in zip(comments, careful, reasons):
        if answer not in (reason, NOT_SURE):
            print(f"  {comment} -> {answer} (should be {reason})")


if __name__ == "__main__":
    main()
