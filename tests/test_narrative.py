"""Open questions: word forms, routing and refusing subjects a report never mentions."""

import json

import pytest

from evaluation.narrative import norm
from finrag.paints import ROOT
from finrag import provider, ranking
from finrag.research import absent, ask, printed, stem, subject


def passed(report, page, question, needed):
    sources = ask(question, [report])["sources"]
    if page is None:
        return not sources
    return all(any(norm(part) in norm(s["text"]) for s in sources if s["page"] == page) for part in needed)


@pytest.mark.parametrize("name, minimum", [("narrative_fresh", 19), ("narrative_fresh2", 20), ("narrative_fresh3", 31), ("narrative_fresh4", 22)])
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


@pytest.mark.parametrize(
    "report, question, page, words",
    [
        ("asian-2023", "How did Asian Paints improve margins through emulsion manufacturing?", 34, "reduced monomer"),
        ("akzo-2024", "Which industries drove demand in the coatings business?", 18, "infrastructure, power and automotive"),
        ("sirca-2023", "What drove top line growth despite challenges?", 15, "increase in volume"),
        ("indigo-2026", "Where is Apple Chemie expanding?", 7, "Madhya Pradesh"),
    ],
)
def test_earlier_commentary_failures_find_the_right_passage(report, question, page, words):
    assert passed(report, page, question, [words])


@pytest.mark.parametrize(
    "report, question",
    [
        ("berger-2025", "Why did the company acquire a cement plant?"),
        ("berger-2026", "Why did the company shut down its dealer network?"),
        ("asian-2024", "Why did the company sell its waterproofing business?"),
        ("asian-2026", "What is the best colour for a kitchen?"),
    ],
)
def test_words_that_occur_do_not_make_a_false_premise_true(report, question):
    assert not ask(question, [report])["sources"]


@pytest.mark.parametrize("question", ["What does the report disclose about powder coatings?", "What risks were disclosed?"])
def test_topic_requests_are_not_held_to_one_answering_sentence(question, monkeypatch):
    monkeypatch.setattr(ranking, "answers", lambda *_: False)
    assert ask(question, ["asian-2026"])["sources"]


def test_quotation_may_differ_in_line_breaks_only():
    passage = "Energy efficient Agitators\ndeveloped for Mixing  Tanks, resulting in savings."
    assert printed("Agitators developed for Mixing Tanks, resulting", passage) == "Agitators\ndeveloped for Mixing  Tanks, resulting"
    assert printed("Agitators developed for Mixing Tanks, resulted", passage) is None
    assert printed("Agitators for Mixing Tanks", passage) is None


def test_gemini_quotation_with_other_line_breaks_is_kept(monkeypatch):
    """The first live run lost this correct answer, because the PDF breaks the line elsewhere."""
    seen = {}

    def choose(template, payload, ids, field):
        seen.update(payload["evidence"])
        for key, text in payload["evidence"].items():
            flat = " ".join(text.split())
            if "enormous energy savings" in flat:
                start = flat.index("Energy efficient Hydrofoil")
                return [{"id": key, field: flat[start : flat.index("enormous energy savings") + 23]}]
        return []

    monkeypatch.setattr(provider, "generate", choose)
    answer = ask("How did hydrofoil agitators help reduce energy use?", ["berger-2022"], True)
    assert len(seen) == 6 and [s["page"] for s in answer["sources"]] == [113]


@pytest.mark.parametrize(
    "question",
    [
        "How did Asian Paints improve margins through emulsion manufacturing in FY2023?",
        "For Asian Paints FY2023: How did the company improve margins through emulsion manufacturing?",
        "How were margins improved through emulsion manufacturing at Asian Paints in FY 2022-23?",
    ],
)
def test_naming_company_and_year_does_not_change_the_answer(question):
    """The live check found this: the names lowered the answer score, and the question was refused."""
    assert 34 in [s["page"] for s in ask(question, ["berger-2026"])["sources"]]


def test_subject_leaves_only_the_question():
    assert subject("why did berger paints india limited costs rise in 2024-25?") == "why did the company costs rise?"
    assert subject("for sirca fy2026: why did demand fall?") == "why did demand fall?"
