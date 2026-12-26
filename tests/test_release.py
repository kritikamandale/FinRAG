from collections import defaultdict, deque

from fastapi.testclient import TestClient
import pytest

from finrag import api, access
from finrag.query import parse


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(access, "ACCOUNTS", tmp_path / "accounts")
    monkeypatch.setattr(api, "UPLOADS", tmp_path / "uploads")
    monkeypatch.setattr(access, "windows", defaultdict(deque))
    with TestClient(api.app, headers={"X-Finrag":"1"}) as browser:
        key = access.issue("review")
        assert browser.post("/api/session",json={"username":"review","key":key}).status_code == 200
        yield browser


def test_revocation_and_validation(client):
    assert client.get("/api/benchmark").status_code == 200
    assert "no-store" in client.get("/api/reports").headers["cache-control"]
    assert client.post("/api/ask",json=dict(report="demo",question="x"*17000)).status_code == 413
    assert client.post("/api/ask",json=dict(report="demo",question="x"*901)).status_code == 422
    assert client.post("/api/session",json={"username":"?", "key":"sensitive"}).text.find("sensitive") == -1
    (access.ACCOUNTS / (access.digest("review")+".json")).unlink()
    assert client.get("/api/benchmark").status_code == 401


def test_cloud_budget(client,monkeypatch):
    monkeypatch.setattr(api,"report",lambda _: (_ for _ in ()).throw(ValueError()))
    request = dict(report="berkshire",question="Revenue?",cloud=True)
    for i in range(10):
        res=client.post("/api/ask",json=request)
        assert res.text.count("event: failure")==1 and "event: answer" not in res.text
        assert "index or source" in res.text
    blocked=client.post("/api/ask",json=request)
    assert blocked.status_code==429 and "Retry-After" in blocked.headers


@pytest.mark.parametrize("q",["Revenue per ticket", "Income per branch", "Revenue divided by visits"])
def test_unknown_denominator(q):
    assert parse(q).kind=="unavailable"


def test_formula_and_aliases():
    assert parse("Diluted earnings per share").metrics==("diluted EPS",)
    assert parse("Stockholders’ equity").metrics==("shareholders' equity",)
    assert parse("Cash used in investing activities").metrics==("investing cash flow",)
    assert parse("What drove higher selling expenses?").narrative


def test_cold_start_denied(monkeypatch,tmp_path):
    monkeypatch.setattr(access, "ACCOUNTS",tmp_path/"empty")
    browser=TestClient(api.app)
    assert browser.get("/api/reports").status_code==401
    assert browser.post("/api/ask",json={}).status_code==403


def test_launcher_memory_watchdog(monkeypatch, tmp_path):
    from unittest.mock import MagicMock
    launcher = MagicMock()
    launcher.poll.return_value = None
    worker = MagicMock()
    worker.memory_info.return_value.rss = 1600 * 1024**2
    parent = MagicMock()
    parent.memory_info.return_value.rss = 1
    parent.children.return_value = [worker]
    command = MagicMock()
    command.return_value.__enter__.return_value = launcher
    monkeypatch.setattr(api.subprocess, "Popen", command)
    monkeypatch.setattr(api.psutil, "Process", lambda pid: parent)
    monkeypatch.setattr(api.psutil, "wait_procs", MagicMock())
    with pytest.raises(api.HTTPException, match="memory limit"):
        api.build(tmp_path, "fixture")
    worker.kill.assert_called_once()
    launcher.kill.assert_called_once()
    assert "GEMINI_API_KEY" not in command.call_args.kwargs["env"]


def test_scale_source_preserved():
    from finrag.finance import financial
    import json
    meta = api.DATA / "metadata" / "apple-2025.json"
    if not meta.exists():
        pytest.skip("Public metadata required")
    doc = json.loads(meta.read_bytes())
    result = financial("Apple FY2025 revenue in billions", [doc])
    assert result["values"] == ["416.161"]
    assert result["sources"][0]["raw"] == "416,161"
    assert result["sources"][0]["unit"] == "millions"
