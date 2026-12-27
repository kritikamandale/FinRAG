from fastapi.testclient import TestClient

from finrag import api
from finrag.answers import MISSING, period_guard, verify


def test_period_and_scale():
    records = {
        "E1": {
            "text": "Balance sheet (dollars in millions) / Liabilities / 2024 = 36 ; 2023 = 12",
            "page": 2,
        }
    }
    assert period_guard("Assets 2034?", records, "2023 assets") == MISSING
    assert period_guard("Liabilities 2024?", records, "2023 liabilities") == MISSING
    assert "millions" in verify(
        [{"id": "E1", "claim": "Liabilities were 36 in 2024."}], records
    )
    assert (
        verify([{"id": "E1", "claim": "Liabilities were 36 billion in 2024."}], records)
        == MISSING
    )


def test_workspace(tmp_path, monkeypatch):
    client = TestClient(api.app, headers={"X-Finrag": "1"})
    monkeypatch.setattr(api.access, "ACCOUNTS", tmp_path / "accounts")
    login = lambda name: dict(username=name, key=api.access.issue(name))
    assert client.get("/api/reports").status_code == 401
    assert client.post("/api/session", json=login("alice")).status_code == 200
    bad = client.post("/api/reports", files={"file": ("bad.pdf", b"hello")})
    assert bad.status_code == 405
    reports = client.get("/api/reports").json()["reports"]
    assert len(reports) == 35 and len({r["issuer"] for r in reports}) == 7
    assert client.get("/api/reports/berkshire/pdf").status_code == 404
    for key, status in [("demo", 404), ("asian-2026", 200)]:
        response = client.post(
            "/api/ask",
            json=dict(report=key, question="Compare revenue", compare=["berger-2026"]),
        )
        assert response.status_code == status
    assert "event: answer" in response.text and "11,880.2500" in response.text
    assert client.delete("/api/session").status_code == 200
    assert client.get("/api/reports").status_code == 401
