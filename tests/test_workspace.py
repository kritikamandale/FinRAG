from fastapi.testclient import TestClient
import pytest

from finrag import api
from finrag.answers import period_guard, MISSING, verify
from finrag.index import ROOT


def test_period_and_scale():
    records = {"E1": {"text":"Balance sheet (dollars in millions) / Liabilities / 2024 = 36 ; 2023 = 12", "page":2}}
    assert period_guard("Assets 2034?", records, "2023 assets") == MISSING
    assert period_guard("Liabilities 2024?", records, "2023 liabilities") == MISSING
    assert "millions" in verify([{"id":"E1","claim":"Liabilities were 36 in 2024."}],records)
    assert verify([{"id":"E1","claim":"Liabilities were 36 billion in 2024."}],records) == MISSING


def test_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "UPLOADS", tmp_path)
    client = TestClient(api.app, headers={"X-Finrag":"1"})
    monkeypatch.setattr(api.access, "ACCOUNTS", tmp_path / "accounts")
    login = lambda name: dict(username=name, key=api.access.issue(name))
    assert client.get("/api/reports").status_code == 401
    assert client.post("/api/session", json=login("alice")).status_code == 200
    bad = client.post("/api/reports", files={"file":("bad.pdf",b"hello")})
    assert bad.status_code == 422
    data = (ROOT/"examples/northstar.pdf").read_bytes()
    uploaded = client.post("/api/reports", files={"file":("example.pdf",data)})
    assert uploaded.status_code == 201
    key = uploaded.json()["id"]
    assert client.get(f"/api/reports/{key}/pdf").content == data
    assert any(r["id"] == key for r in client.get("/api/reports").json()["reports"])
    stream = client.post("/api/ask", json=dict(report=key,question="Revenue in FY 2025?"))
    assert stream.headers["content-type"].startswith("text/event-stream")
    assert "event: status" in stream.text and "event: answer" in stream.text
    assert "150 [PDF p. 2]" in stream.text
    assert client.post("/api/ask", json=dict(report="missing",question="Revenue?")).status_code == 404
    assert len(client.get("/api/benchmark").json()) == 20
    assert client.post("/api/ask", json=dict(report=key, question="Revenue?", cloud=True)).status_code == 403
    other = TestClient(api.app, headers={"X-Finrag":"1"})
    assert other.post("/api/session", json=login("bob")).status_code == 200
    assert other.get(f"/api/reports/{key}/pdf").status_code == 404
    assert other.post("/api/ask", json=dict(report=key, question="Revenue?")).status_code == 404
    assert key not in [r["id"] for r in other.get("/api/reports").json()["reports"]]
    assert client.delete("/api/session").status_code == 200
    assert client.get("/api/reports").status_code == 401


@pytest.mark.skipif(not (api.DATA/"berkshire.npz").exists(), reason="local report required")
def test_scope_and_multi_part():
    rep = api.report(api.DATA/"berkshire.npz")
    assert rep.search("Net cash flows from operating activities in 2023 and 2024")[0]["page"] == 92
    assert rep.search("Parent company net cash flows from operating activities")[0]["page"] == 142
    pages = {h["page"] for h in rep.search("Give insurance premiums earned and the location of GEICO headquarters.")}
    assert {25,90} <= pages


def test_public_catalog(tmp_path, monkeypatch):
    from shutil import copyfile
    monkeypatch.setattr(api, "LIBRARY", tmp_path)
    monkeypatch.setattr(api, "SOURCES", {"issuer-2025": ["Issuer", "https://example.org/report.pdf"]})
    assert not any(k == "issuer-2025" for k, *_ in api.catalog())
    copyfile(ROOT / "examples/northstar.pdf", tmp_path / "issuer-2025.pdf")
    assert not any(k == "issuer-2025" for k, *_ in api.catalog())
    from finrag.index import build
    build(tmp_path / "issuer-2025.pdf", tmp_path / "issuer-2025.npz", api.encoder())
    info = api.summary("issuer-2025", *api.lookup("issuer-2025"))
    assert (info["name"], info["year"], info["pages"], info["tableRows"]) == ("Issuer", 2025, 2, 3)
    assert info["source"] == "https://example.org/report.pdf"
