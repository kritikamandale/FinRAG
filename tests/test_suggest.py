"""Suggestions after a refusal: they fit, they work, and they stay quiet when nothing fits."""

import pytest

from evaluation import suggestions as sets
from finrag import suggest
from finrag.conversation import Scope
from finrag.research import ask


def search(question):
    return ask(question, sets.LATEST)


def offered(question, previous=None):
    return suggest.suggestions(question, search, previous)


@pytest.mark.parametrize("name, fitting, silent", [("tuning", 20, 10), ("held out", 22, 12), ("final", 18, 10)])
def test_question_sets(name, fitting, silent):
    rows = sets.check(name)
    assert sum(r[0] for r in rows if r[3]) >= fitting
    assert sum(r[0] for r in rows if not r[3]) >= silent


@pytest.mark.parametrize("name", [*suggest.FIGURES, *suggest.TOPICS])
def test_every_meaning_has_a_question_with_an_answer(name):
    for companies, years in (["berger"], [2025]), (["asian", "berger"], [2026]), (list(suggest.NAMES), [2026]):
        answer = search(suggest.wording(name, companies, years))
        assert answer["sources"], (name, companies)
        assert {s["report"] for s in answer["sources"]} <= {f"{c}-{years[-1]}" for c in companies}
        assert bool(answer["results"]) == (name in suggest.FIGURES)


def test_suggestions_keep_company_and_year():
    assert offered("how much did sirca earn in 2024")[0] == "Sirca Paints profit after tax in FY2024"
    assert offered("how much did indigo earn in 2022")[0] == "Indigo Paints profit after tax in FY2022 standalone"
    assert offered("how much did begrer earn in 2025")[0] == "Berger Paints profit after tax in FY2025"


def test_suggestions_use_the_conversation():
    scope = Scope(reports=["berger-2024"], metrics=["revenue"], basis="consolidated")
    assert offered("how much debt is there", scope) == ["Berger Paints debt to equity in FY2024"]


@pytest.mark.parametrize("question", ["nippon paint earnings", "how much did pidilite earn", "sales of shelmac", "how much did asian paints earn in 2031", "hmm", "?"])
def test_nothing_is_suggested_for_other_companies_or_years(question):
    assert offered(question) == []
