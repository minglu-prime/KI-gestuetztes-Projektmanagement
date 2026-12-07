"""Rules for the two three-item blocks in a timed case."""

import json

CATEGORIES = ["dependencies", "resources", "milestones", "risk", "replanning", "cost"]


def valid_choices(options, count=None):
    return (
        isinstance(options, list)
        and (count is None or len(options) == count)
        and len(options) >= 2
        and all(isinstance(x, str) and x.strip() for x in options)
        and len(set(options)) == len(options)
    )


def validate(materials):
    survey = materials.get("survey")
    if (
        not isinstance(survey, dict)
        or len(survey) != 6
        or not valid_choices(materials["practice"].get("options"), 4)
    ):
        raise ValueError(
            "Sechs Feedbackfragen und eine Übung mit vier Optionen erforderlich."
        )
    for item in survey.values():
        if (
            not isinstance(item, list)
            or len(item) != 2
            or not isinstance(item[0], str)
            or not item[0].strip()
            or not valid_choices(item[1])
        ):
            raise ValueError("Ungültige Feedbackfrage.")
    for case in materials["cases"].values():
        items = case.get("questions")
        if not isinstance(items, list) or len(items) != 6:
            raise ValueError("Sechs Fragen je Fall erforderlich.")
        for category, q in zip(CATEGORIES, items):
            if (
                not isinstance(q, dict)
                or q.get("id") != category
                or not isinstance(q.get("text"), str)
                or not q["text"].strip()
                or not valid_choices(q.get("options"), 4)
                or type(q.get("correct")) is not int
                or q["correct"] not in range(4)
            ):
                raise ValueError(f"Ungültige Frage für {category}.")


def choices(value, complete=False):
    try:
        values = json.loads(value) if value else [None] * 3
    except (ValueError, RecursionError):
        raise ValueError("Ungültiges Antwortformat.") from None
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError("Drei Antworten pro Block erforderlich.")
    for choice in values:
        if choice is None and not complete:
            continue
        if type(choice) is not int or choice not in range(4):
            raise ValueError("Bitte für jede Frage eine der vier Optionen wählen.")
    return values


def score(state, row):
    questions = state["materials"]["cases"][row["case_id"]]["questions"]
    answers = choices(row["final"]["plan"]) + choices(row["final"]["risks"])
    correct = {q["id"]: answer == q["correct"] for q, answer in zip(questions, answers)}
    return {
        "points": sum(correct.values()),
        "correct": correct,
        "unanswered": answers.count(None),
    }
