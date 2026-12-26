import copy
import json

import pytest

from finrag import finance, narrative
from finrag.answers import MISSING
from finrag.api import lookup, report
from finrag.index import ROOT
from finrag.query import parse
from finrag.rag_chain import ask_reports


@pytest.fixture
def apple():
    p = ROOT / "data/metadata/apple-2025.json"
    if not p.exists():
        pytest.skip("Requires public metadata")
    return json.loads(p.read_text())


def test_intent():
    assert parse("AAPL FY25 revenue in USD").companies == ("apple",)
    assert parse("AAPL FY25 revenue in USD").years == (2025,)
    assert parse("AAPL FY25 revenue in USD").currency == "USD"
    assert parse("Compare TSLA and NVDA revenue in 2025").kind == "cross_company"
    assert parse("Why did operating expenses increase?").narrative
    assert parse("What factors affected revenue growth?").narrative
    assert parse("What is management's outlook?").narrative
    assert parse("What is profit?").reason
    assert parse("current ratio").years == ()
    assert parse("current ratio").statements == ("balance",)


@pytest.mark.parametrize(
    "q,n",
    [
        ("Revenue", 1),
        ("AAPL revenue FY24 and FY25", 2),
        ("ROE", 3),
        ("FCF", 2),
        ("YoY revenue", 2),
        ("current ratio", 2),
    ],
)
def test_minimum(apple, q, n):
    result = finance.financial(q, [apple])
    assert len(result["sources"]) == len(result["candidates"]) == len(result["used"]) == n
    assert len({s["record_id"] for s in result["sources"]}) == n
    assert all(s["cited"] and s["raw"] in s["text"] for s in result["sources"])
    assert result["debug"]["plan"].original == q
    assert any(r["reason"] == "year" for r in result["debug"]["alternatives"])


@pytest.mark.parametrize(
    "q",
    [
        "AAPL revenue Q3 2025",
        "NVDA revenue",
        "Apple revenue in EUR",
        "Apple's revenue this year",
        "Netflix's revenue",
        "net income for 2025 and 2011",
        "debt to equity",
        "profit",
        "Apple revenue balance sheet",
        "revenue growth from 2023 to 2025",
    ],
)
def test_fail_closed(apple, q, monkeypatch):
    monkeypatch.setattr(finance, "choose", lambda *_: pytest.fail("unnecessary Gemini request"))
    r = finance.financial(q, [apple], True)
    assert r["answer"] == MISSING and not r["used"] and not r["sources"]


def test_consistency(apple):
    r = next(f for f in apple["facts"] if f["year"] == 2025 and f["metric"] == "revenue")
    apple["facts"].append(copy.deepcopy(r))
    assert len(finance.financial("revenue", [apple])["used"]) == 1
    apple["facts"][-1]["page"] += 1
    assert finance.financial("revenue", [apple])["answer"] == MISSING
    apple["facts"].pop()
    for k, bad in (
        ("raw", "999"),
        ("period_type", "quarter"),
        ("unit", ""),
        ("currency", "EUR"),
        ("page", 500),
        ("statement_type", "balance"),
    ):
        old = r[k]
        r[k] = bad
        assert finance.financial("revenue", [apple])["answer"] == MISSING
        r[k] = old


def test_narrative_provenance(apple, monkeypatch):
    title, path, idx = lookup("apple-2025")
    selected = [("apple-2025", title, path, report(idx))]
    q = "What drove growth in Services net sales?"
    r = ask_reports(q, selected)
    assert r["sources"][0]["page"] == 26
    assert all(s["text"] in r["answer"] and s["record_id"] for s in r["sources"] if s["cited"])
    monkeypatch.setattr(narrative, "generate", lambda *a, **k: [{"id": "S0", "page": "999"}])
    assert ask_reports(q, selected, True)["answer"] == MISSING
    assert ask_reports("Why did revenue decline in 2035?", selected)["answer"].startswith(MISSING)
