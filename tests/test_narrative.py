"""Open questions: word forms, routing and refusing subjects a report never mentions."""

import json

import pytest

from finrag.paints import ROOT
from finrag.research import absent, ask, stem


def passed(report, page, question, needed):
    sources = ask(question, [report])["sources"]
    if page is None:
        return not sources
    found = " ".join(" ".join(s["text"].split()).lower() for s in sources if s["page"] == page)
    return all(part.lower() in found for part in needed)


@pytest.mark.parametrize("name, minimum", [("narrative_fresh", 16), ("narrative_fresh2", 19)])
def test_blind_sets_do_not_get_worse(name, minimum):
    cases = json.loads((ROOT / f"evaluation/{name}.json").read_text(encoding="utf8"))
    assert sum(passed(*case) for case in cases) >= minimum


def test_word_forms_share_a_stem():
    assert "improvement".startswith(stem("improving")) and "industry".startswith(stem("industries"))
    assert stem("cost") == "cost"


def test_subject_the_report_never_mentions_is_refused_by_name():
    answer = ask("How did the submarine project affect capacity?", ["nerolac-2024"])
    assert not answer["sources"] and "never mentions: submarine" in answer["answer"]


@pytest.mark.parametrize("question", ["What drove favorable margins?", "How did capex change demand planning?"])
def test_spelling_and_glossary_words_are_not_missing(question):
    assert absent(question.lower(), "indigo-2025") == []


@pytest.mark.parametrize(
    "question",
    [
        "Please tell me why raw material costs changed", "Summarise what management says about demand",
        "Can you explain briefly how margins improved?", "Give me an overview of the risks mentioned",
        "What does the report say about dealers, and where is that written?", "Discuss the competition the company faces",
    ],
)  # fmt: skip
def test_ordinary_question_words_are_not_subjects(question):
    assert absent(question.lower(), "berger-2025") == []


@pytest.mark.parametrize(
    "question",
    ["What does Berger say about dealers?", "What does the report say about raw material prices?",
     "Tell me about raw material prices", "How are raw material prices described?"],
)  # fmt: skip
def test_natural_open_questions_are_searched(question):
    answer = ask(question, ["berger-2026"])
    assert answer["kind"] == "passage" and answer["sources"]


def test_indigo_outlook_cites_the_reasons_for_better_margins():
    """The strict label accepts page 7 only. Page 54 states the same outlook with its causes."""
    answer = ask("What factors supported the outlook for improving margins?", ["indigo-2025"])
    text = " ".join(answer["sources"][0]["text"].split())
    assert answer["sources"][0]["page"] == 54
    assert "favourable cost landscape" in text and "premium emulsions" in text
