"""Typing mistakes: corrected only after a refusal, never into another company or measure."""

import pytest

from evaluation import typos
from finrag import spelling
from finrag.research import ask


def figures(question, **more):
    return typos.figures(typos.answer(question, **more))


@pytest.mark.parametrize(
    "typed, meant",
    [
        ("what is the revenue of all the companiese in 2026", "Compare revenue of all seven companies in FY2026"),
        ("Begrer Paints revenue FY2026", "Berger revenue FY2026"),
        ("asian pants revenue 2026", "Asian Paints revenue FY2026"),
        ("akzo noble india revenue 2024", "Akzo Nobel India revenue FY2024"),
        ("whats the net proft margin of berger in 2026", "Berger net profit margin FY2026"),
        ("berger profit aftr tax 2026", "Berger profit after tax FY2026"),
        ("Asian paints ebidta 2026", "Asian Paints EBITDA FY2026"),
        ("berger turnover 2026", "Berger revenue FY2026"),
        ("who earned the most revenue in 2026", "Compare revenue of all seven companies in FY2026"),
        ("What was the current assetss of Indigo Paints in 2026?", "Indigo Paints current assets FY2026"),
    ],
)
def test_typed_question_gets_the_answer_it_meant(typed, meant):
    answer = typos.answer(typed)
    assert typos.figures(answer) == figures(meant) != []
    assert answer["read_as"] != typed


def test_commentary_question_is_corrected_too():
    pages = lambda q: [(s["report"], s["page"]) for s in typos.answer(q)["sources"]]  # noqa: E731
    assert pages("What did Bergr say about raw materail prices in FY2026?") == pages("What did Berger say about raw material prices in FY2026?") != []


def test_follow_up_is_corrected_within_the_conversation():
    from finrag.conversation import Scope, scope_for

    first = ask("Asian Paints EBITDA growth FY2025", typos.LATEST)
    scope = scope_for("Asian Paints EBITDA growth FY2025", typos.LATEST, first)
    scope = scope if isinstance(scope, Scope) else Scope(**scope)
    assert figures("What about Begrer?", context=scope) == figures("Berger EBITDA growth FY2025")


@pytest.mark.parametrize("word", "merger verger burger noble ebita ebt nippon kamdhenu grasim jotun primers scales pat pbt ebit".split())
def test_real_words_and_other_names_stay(word):
    assert spelling.correct_word(word) == word


def test_known_words_never_change():
    assert [w for w in spelling.KNOWN if spelling.correct_word(w) != w] == []


@pytest.mark.parametrize("question", ["Nippon Paint revenue 2026", "Pidilite revenue 2026", "Shalimar EBT FY2024", "merger revenue FY2026"])
def test_unknown_names_and_measures_are_still_refused(question):
    assert typos.answer(question)["sources"] == []


@pytest.mark.parametrize("question", ["Asian Paints revenue FY2026", "Berger inventory turnover FY2026", "What did Berger say about demand in FY2026?"])
def test_understood_question_is_never_reread(question):
    assert "read_as" not in typos.answer(question)


def test_correction_still_leads_to_the_question_back():
    answer = typos.answer("Shalimaar profit FY2024")
    assert "Which profit do you need?" in answer["answer"] and answer["read_as"] == "Shalimar profit FY2024"


def test_random_typos_never_give_another_figure():
    counts, other = typos.run(total=120, seed=5)
    assert other == [] and counts["right"] > 0.85 * sum(counts.values())


def test_works_without_the_dictionary(monkeypatch, tmp_path):
    monkeypatch.setattr(spelling, "MODEL", tmp_path)
    spelling.dictionary.cache_clear()
    spelling.correct_word.cache_clear()
    try:
        assert spelling.correct_word("companiese") == "companiese"
    finally:
        monkeypatch.undo()
        spelling.dictionary.cache_clear()
        spelling.correct_word.cache_clear()
