import pytest

from finrag.conversation import Scope, resolve, scope_for
from finrag.research import ask


def test_followup():
    selection = ["sirca-2026"]
    question = "Compare Asian Paints and Berger revenue growth"
    for q, metric, count in [
        (question, "revenue growth", 2),
        ("What about their profitability?", "net profit margin", 2),
        (
            "Which one performed better over the previous three years?",
            "net profit margin",
            6,
        ),
        ("And FY2024?", "net profit margin", 2),
    ]:
        query, keys = resolve(q, selection, None if q == question else context)
        result = ask(query, keys)
        assert len(result["results"]) == count, query
        assert {r["metric"] for r in result["results"]} == {metric}
        context = Scope(**scope_for(query, keys, result))
    q, keys = resolve("Explain why", selection, context)
    assert ask(q, keys)["kind"] == "passage"
    assert resolve("revenue", selection, context) == ("revenue", selection)


def test_context_basis_and_validation():
    context = Scope(reports=["indigo-2023"], metrics=["revenue"], basis="standalone")
    q, keys = resolve("What about FY22?", ["asian-2026"], context)
    assert ask(q, keys)["results"][0]["basis"] == "standalone"
    with pytest.raises(ValueError):
        resolve("why", keys, context.model_copy(update={"metrics": ["made-up"]}))
