import json
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from finrag import api, finance
from finrag.answers import MISSING
from finrag.extract import borderless, parse_table
from finrag.statements import analyze, measure, number, period_type


def get(name):
    path = api.DATA / f"metadata/{name}.json"
    if not path.exists():
        pytest.skip("Requires enriched public library")
    return json.loads(path.read_text())


def test_values():
    assert number("(1,234.70)") == Decimal("-1234.70")
    for v in ("(2", "1,2", "—", "", "0.3%", "(-2)"):
        assert number(v) is None
    assert number("0") == 0
    assert measure("EUR in thousands", "USD") == ("EUR", "thousands")
    assert measure("USD and GBP in millions") == (None, "millions")
    assert period_type("Q2 2023") == "quarter" and period_type("six months ended") == "YTD"


def test_headers():
    h = ["metric", "2024", "2023"]
    records, _ = parse_table([h, ["A", "1", ""], h, ["B", "(10)", "2"]], "caption", 3, "p3")
    assert len(records) == 2 and records[0]["values"]["2023"] == ""
    page = "Consolidated Balance Sheets\n(in millions)\n2024 2023\nCash and cash equivalents 50 40\nOther 5 6\nTotal current assets 55 46"
    other = (
        page.replace("Sheets", "Sheets (continued)")
        .replace("Cash and cash equivalents", "Current liabilities")
        .replace("current assets", "liabilities")
    )
    result = analyze(dict(pages=[page, other, other.replace("2024 2023", "")], report_currency="USD"))
    assert [r["page"] for r in result["facts"] if r["metric"] == "total liabilities"] == [2, 2]
    assert any("Page 3" in s for s in result["issues"])
    assert not borderless(page.replace("(in", "Quarter (in"), 1)[0]


@pytest.mark.parametrize(
    "q,expected",
    [
        ("revenue growth", "6.43"),
        ("net profit margin", "26.92"),
        ("gross profit margin", "46.91"),
        ("operating margin", "31.97"),
        ("current ratio", "0.89"),
        ("return on equity", "171.42"),
        ("free cash flow", "98767"),
        ("debt to equity", "0.40"),
    ],
)
def test_real(q, expected):
    d = get("walmart-2025" if q == "debt to equity" else "apple-2025")
    result = finance.financial(q, [d])
    assert result["values"] == [expected]
    assert all(f"[{r['document_id']} p. {r['page']}]" in result["answer"] for r in result["used"])


def test_guards(monkeypatch):
    doc = get("apple-2025")
    for q in [
        "net income 2030",
        "Tesla revenue",
        "Q1 revenue",
        "debt to equity",
        "YTD net income",
        "services revenue",
        "basic EPS",
        "revenue FY2025 and FY2012",
    ]:
        assert finance.financial(q, [doc])["answer"] == MISSING
    monkeypatch.setattr(finance, "choose", lambda *_: [{"id": "F0", "value": "-416161"}])
    assert finance.financial("revenue", [doc], True)["answer"] == MISSING
    a, b = finance.financial("current ratio", [doc])["used"]
    for change in [
        dict(currency="INR"),
        dict(year=2023),
        dict(unit=""),
        dict(value="0"),
        dict(period_type="quarter"),
        dict(value=None),
    ]:
        assert finance.calculate("current ratio", [a, {**b, **change}]) is None
    assert finance.calculate("current ratio", [a, dict(b, unit="thousands", value="165631000")])[
        0
    ] == Decimal("0.89")


def test_catalog_sse(tmp_path, monkeypatch):
    get("apple-2025")
    client = TestClient(api.app, headers={"X-Finrag": "1"})
    monkeypatch.setattr(api.access, "ACCOUNTS", tmp_path / "accounts")
    key = api.access.issue("finance")
    assert client.post("/api/session", json=dict(username="finance", key=key)).status_code == 200
    public = [d for d in client.get("/api/reports").json()["reports"] if d["year"]]
    assert len(public) >= 30 and len({d["name"] for d in public}) >= 10

    def ask(also, q):
        return client.post("/api/ask", json={"report": "apple-2025", "compare": also, "question": q})

    assert ask(["apple-2025"], "total assets").status_code == 422
    for key in ("apple-2024", "amazon-2025"):
        response = ask([key], "Compare revenue")
        assert "event: answer" in response.text
        data = json.loads(response.text.split("data: ")[-1])
        assert {h["report"] for h in data["sources"] if h["cited"]} == {"apple-2025", key}
        for h in data["sources"]:
            if h["cited"]:
                assert f"[{h['report']} p. {h['page']}]" in data["answer"]
    assert MISSING in ask([], "FY2030 net income").text
