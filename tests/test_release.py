from collections import defaultdict, deque

import pytest
from fastapi.testclient import TestClient

from finrag import access, api
from finrag.query import parse


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(access, "ACCOUNTS", tmp_path / "accounts")
    monkeypatch.setattr(access, "windows", defaultdict(deque))
    with TestClient(api.app, headers={"X-Finrag": "1"}) as browser:
        key = access.issue("review")
        assert (
            browser.post(
                "/api/session", json={"username": "review", "key": key}
            ).status_code
            == 200
        )
        yield browser


def test_revocation_and_validation(client):
    assert client.get("/api/benchmark").status_code == 200
    assert "no-store" in client.get("/api/reports").headers["cache-control"]
    assert (
        client.post(
            "/api/ask", json=dict(report="demo", question="x" * 17000)
        ).status_code
        == 413
    )
    assert (
        client.post(
            "/api/ask", json=dict(report="demo", question="x" * 901)
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/session", json={"username": "?", "key": "sensitive"}
        ).text.find("sensitive")
        == -1
    )
    (access.ACCOUNTS / (access.digest("review") + ".json")).unlink()
    assert client.get("/api/benchmark").status_code == 401


def test_cloud_budget(client, monkeypatch):
    monkeypatch.setattr(api, "research", lambda *_: (_ for _ in ()).throw(ValueError()))
    request = dict(report="asian-2026", question="Revenue?", cloud=True)
    for i in range(10):
        res = client.post("/api/ask", json=request)
        assert res.text.count("event: failure") == 1 and "event: answer" not in res.text
        assert "configuration" in res.text
    blocked = client.post("/api/ask", json=request)
    assert blocked.status_code == 429 and "Retry-After" in blocked.headers


@pytest.mark.parametrize(
    "q", ["Revenue per ticket", "Income per branch", "Revenue divided by visits"]
)
def test_unknown_denominator(q):
    assert parse(q).kind == "unavailable"


def test_formula_and_aliases():
    assert parse("Diluted earnings per share").metrics == ("diluted EPS",)
    assert parse("Stockholders’ equity").metrics == ("shareholders' equity",)
    assert parse("Cash used in investing activities").metrics == (
        "investing cash flow",
    )
    assert parse("What drove higher selling expenses?").narrative


def test_cold_start_denied(monkeypatch, tmp_path):
    monkeypatch.setattr(access, "ACCOUNTS", tmp_path / "empty")
    browser = TestClient(api.app)
    assert browser.get("/api/reports").status_code == 401
    assert browser.post("/api/ask", json={}).status_code == 403
