"""Defects found by the independent accuracy audit of 31 December 2026, and its recorded result."""

import json

import pytest

from finrag import ledger
from finrag.conversation import Scope, resolve, scope_for
from finrag.paints import BASE, ROOT, URLS, read
from finrag.research import ask


def figures(question, reports=("nerolac-2026",)):
    return [(r["report"], r["metric"], r["value"], r["unit"]) for r in ask(question, list(reports))["results"]]


def follow(*turns):
    context, keys = None, ["asian-2026"]
    for text in turns:
        question, keys = resolve(text, keys, context)
        answer = ask(question, keys)
        scope = scope_for(question, keys, answer)
        context = Scope(**scope) if scope else context
    return [(r["report"], r["metric"], r["value"][:7]) for r in answer["results"]]


@pytest.mark.parametrize(
    "year",
    "FY2025|FY25|FY 25|FY'25|FY’25|FY-25|F.Y. 2025|F.Y.25|FY 2024-25|FY'24-25|2024–25|fiscal 25|financial year 2025|'25|"
    "the year ended 31 March 2025|the year ended March 31, 2025".split("|"),
)
def test_every_way_to_write_a_year_means_that_year(year):
    assert figures(f"Kansai Nerolac PAT {year}") == [("nerolac-2025", "PAT", "1109.33", "INR crore")]


@pytest.mark.parametrize("year", ["FY 205", "FY20255", "year 25", "FY'31", "last year", "the previous year", "March 2025", "CY2025"])
def test_unclear_year_is_refused_instead_of_using_the_latest(year):
    assert figures(f"Kansai Nerolac PAT {year}") == []


def test_counts_of_years_and_companies_are_not_stray_numbers():
    assert len(figures("Berger revenue over the last 3 years")) == 3
    assert len(figures("Compare revenue of all 7 companies FY2025")) == 7


def test_billion():
    assert figures("Asian Paints revenue FY2026 in billion") == [("asian-2026", "revenue", "355.8354", "INR billion")]
    assert figures("Asian Paints revenue FY2026 in USD billion") == []


@pytest.mark.parametrize(
    "text, metric, value",
    [
        ("And its percentage growth?", "revenue growth", "3.08770"),
        ("And the growth?", "revenue growth", "3.08770"),
        ("And the absolute change?", "revenue change", "345.79"),
        ("So how much did it grow?", "revenue growth", "3.08770"),
        ("And its amount?", "revenue", "11544.7"),
    ],
)
def test_leading_and_never_drops_the_operation(text, metric, value):
    assert follow("Berger revenue FY2025", text) == [("berger-2025", metric, value)]


def test_profit_without_a_kind_asks_which_one():
    assert "PBT" in ask("Berger profit FY2025", ["asian-2026"])["answer"]
    assert "EBIT" in ask("Berger operating profit FY2025", ["asian-2026"])["answer"]


def test_stored_ledgers_match_the_parser():
    catalog = read(BASE / "catalog.json")
    skip = ("ledger_hash", "text_hash", "tableRows", "tables")
    for key in URLS:
        meta = {k: v for k, v in catalog[key].items() if k not in skip}
        rows = list(ledger.records(key, read(BASE / "text" / f"{key}.json")["pages"], meta))
        assert rows == read(BASE / "facts" / f"{key}.json"), key


def test_recorded_audit_has_no_wrong_figure():
    data = json.loads((ROOT / "evaluation/accuracy.json").read_text(encoding="utf8"))
    verdicts = data["summary"]["verdicts"]
    assert not verdicts.get("wrong") and data["summary"]["citation_correct"] == data["summary"]["figures"]
    assert {r["company"] for r in data["rows"]} == {k[:-5] for k in URLS}
