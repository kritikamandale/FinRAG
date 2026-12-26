"""Check stored evidence against the current route without spending provider quota."""

import json
import pytest
from finrag import finance
from finrag.index import ROOT
from scripts.evaluate import score


def test_annual_regression(monkeypatch):
    base = ROOT / "evaluation"
    cases = json.loads((base / "questions.json").read_text())
    live = {r["id"]: r for r in json.loads((base / "gemini.json").read_text())}
    docs = {}
    for case in cases:
        for key in case["reports"]:
            path = ROOT / f"data/metadata/{key}.json"
            if not path.exists():
                pytest.skip("Public financial library not indexed")
            if key not in docs:
                docs[key] = json.loads(path.read_text())
    assert len(live) == len(cases) == 50
    for case in cases:
        inputs = [docs[k] for k in case["reports"]]
        local = finance.financial(case["question"], inputs)
        assert score(case, local)["correct"], case["id"]
        trace = live[case["id"]]

        def replay(question, candidates, trace=trace):
            assert [
                [r[k] for k in ("document_id", "page", "metric", "year", "value")] for r in candidates
            ] == trace["candidates"][:len(candidates)]
            assert len(candidates)==len(trace["claims"])
            return trace["claims"]

        monkeypatch.setattr(finance, "choose", replay)
        result = finance.financial(case["question"], inputs, True)
        assert result["answer"] == trace["answer"] and score(case, result) == trace["metrics"]
    assert finance.financial("revenue growth", [docs["apple-2024"], docs["apple-2025"]])["values"] == ["6.43"]
    assert finance.financial("total assets", [docs["berkshire-2023"]])["values"] == ["1069978"]
