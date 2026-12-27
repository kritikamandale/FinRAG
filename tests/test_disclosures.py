from datetime import date

import pytest

from finrag.paints import ROOT, read
from finrag.research import ask


def test_disclosure_dates():
    reports = read(ROOT / "data/paints/catalog.json")
    assert len(reports) == 35
    for report in reports.values():
        assert date.fromisoformat(report["publication_date"]) <= date.fromisoformat(
            report["downloaded"]
        )
        assert report["date_basis"] and report["date_source"].startswith("https://")
    assert reports["sirca-2022"]["publication_date"] == "2022-06-30"
    assert reports["sirca-2022"]["archive_date"] == "2022-07-02"


@pytest.mark.parametrize(
    "key,question,value,page,calculated",
    [
        ("nerolac-2026", "free cash flow", 894.37 - 213.12, 341, True),
        ("sirca-2026", "free cash flow", (4441 - 2781.38) / 100, 132, True),
        ("shalimar-2022", "free cash flow", -45.1536, 143, True),
        ("asian-2026", "gross margin", 100 * (35516.4 - 20001.8) / 35516.4, 41, True),
        ("indigo-2026", "gross margin", 46.52, 36, False),
        ("shalimar-2025", "standalone payables turnover", 2.61, 172, False),
        (
            "asian-2026",
            "standalone cash conversion cycle",
            365 * (1 / 3.2 + 1 / 9.53 - 1 / 5.15),
            215,
            True,
        ),
    ],
)
def test_disclosure_values(key, question, value, page, calculated):
    answer = ask(question, [key])
    (result,) = answer["results"]
    assert float(result["value"]) == pytest.approx(value)
    assert bool(result["formula"]) == calculated
    assert {r["page"] for r in result["inputs"]} == {page}
    assert f"[{key} p. {page}]" in answer["answer"]


@pytest.mark.parametrize(
    "question", ["cash conversion cycle", "What did the football team win?"]
)
def test_missing_basis_or_unrelated_question(question):
    response = ask(question, ["asian-2026"])
    assert not response["sources"] and not response["results"]
