from decimal import Decimal

import pytest

from finrag.ledger import amount
from finrag.ratios import calculate
from finrag.research import ask, verify


@pytest.mark.parametrize(
    "q",
    [
        "Revenue FY1999",
        "Tesla revenue",
        "Q1 revenue",
        "stock price prediction",
        "revenue per employee",
        "Should I buy Asian Paints?",
        "profit",
        "Indigo revenue FY23",
        "Revenue in USD",
    ],
)
def test_abstain(q):
    assert not ask(q, ["asian-2026"])["sources"]


def test_scope():
    items = ask("Compare revenue growth across all seven companies", ["asian-2026"])[
        "results"
    ]
    assert len(items) == 7
    assert all([r["period"] for r in item["inputs"]] == [2026, 2025] for item in items)
    assert len(ask("Berger PAT FY2022 to FY2026", ["akzo-2026"])["results"]) == 5
    assert (
        ask("Indigo standalone FY23 revenue", ["asian-2026"])["results"][0]["value"]
        == "1073.3343"
    )


def test_guards():
    assert amount("(1,123.50)") == Decimal("-1123.50") and amount("-") is None
    rows = ask("current ratio", ["nerolac-2026"])["results"][0]["inputs"]
    assert rows[0]["raw"] == "5773.67"
    for change, exc in [
        ({"currency": "USD"}, ValueError),
        ({"basis": "standalone"}, StopIteration),
        ({"period": 2021}, StopIteration),
        ({"value": "0", "crore": "0"}, ArithmeticError),
    ]:
        with pytest.raises(exc):
            calculate(
                [rows[0], {**rows[1], **change}],
                "nerolac-2026",
                "consolidated",
                "current ratio",
            )
    with pytest.raises(ValueError):
        verify({"sources": [{**rows[0], "text": "fabrication"}]})


def test_narrative():
    response = ask(
        "What does management disclose about raw material costs?", ["asian-2026"]
    )
    assert response["sources"] and all(
        r["report"] == "asian-2026" for r in response["sources"]
    )


def test_disclosed_purchases():
    result = ask("Akzo standalone cash conversion cycle", ["asian-2026"])["results"][0]
    assert round(Decimal(result["value"]), 2) == Decimal("44.22")
    assert all(r["basis"] == "standalone" for r in result["inputs"])
    assert not ask("Acme revenue", ["asian-2026"])["results"]
