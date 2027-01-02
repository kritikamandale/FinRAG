"""The web page for people without a key: what it opens, what it keeps closed and its limits."""

import importlib
import json
import re
from collections import defaultdict, deque
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from finrag import access, api, paints

MARK = {"X-Finrag": "1"}
ASK = dict(question="Asian Paints EBITDA growth FY2025")


@pytest.fixture
def page(monkeypatch, tmp_path):
    """The API with the page switched on, as the Space runs it."""
    monkeypatch.setattr(access, "ACCOUNTS", tmp_path / "accounts")
    monkeypatch.setattr(access, "windows", defaultdict(deque))
    monkeypatch.setenv("FINRAG_PAGE", "1")
    monkeypatch.setenv("SPACE_HOST", "critika-finrag.hf.space")
    monkeypatch.setenv("GEMINI_API_KEY", "never-used")
    yield TestClient(importlib.reload(api).app)
    monkeypatch.undo()
    importlib.reload(api)


def guest(client, body, address=None):
    return client.post("/api/guest", json=body, headers={**MARK, **({"X-Forwarded-For": address} if address else {})})


def test_page_is_off_unless_switched_on():
    client = TestClient(api.app)
    assert client.get("/", follow_redirects=False).status_code == 307
    assert guest(client, ASK).status_code == 401


def test_page_runs_only_its_own_script(page):
    reply = page.get("/")
    policy = reply.headers["content-security-policy"]
    assert reply.status_code == 200 and "text/html" in reply.headers["content-type"]
    for tag in ("style", "script"):
        text = re.search(f"<{tag}>(.*?)</{tag}>", reply.text, re.S)[1]
        assert api.inline_hash(text) in policy
    assert "unsafe" not in policy and "default-src 'none'" in policy
    assert "frame-ancestors 'self' https://huggingface.co" in policy
    # Answers are placed as text. A report or a question can never become markup.
    assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\bon\w+=\"", reply.text)


def test_visitor_gets_the_same_answer_as_the_api(page):
    key = access.issue("program")
    mine = guest(page, ASK).json()
    assert mine["figures"][0]["value"].startswith("-24.3816") and mine["citations"][0]["page"] == 223
    assert mine == page.post("/api/query", json=ASK, headers={"X-API-Key": key}).json()
    follow = guest(page, dict(question="What about FY2026?", context=mine["context"])).json()
    assert follow["figures"][0]["report"] == "asian-2026"


def test_visitor_sees_how_a_misspelled_question_was_read(page):
    reply = guest(page, dict(question="what is the revenue of all the companiese in 2026")).json()
    assert len(reply["figures"]) == 7 and reply["read_as"] == "what is the revenue of all the companies in 2026"


def test_visitor_opens_nothing_else(page):
    assert page.post("/api/query", json=ASK, headers=MARK).status_code == 401
    assert page.post("/api/ask", json=dict(ASK, report="asian-2026"), headers=MARK).status_code == 401
    assert page.get("/api/reports").status_code == 401 and page.get("/api/benchmark").status_code == 401
    assert page.get("/api/guest").status_code == 401
    assert page.post("/api/guest", json=ASK).status_code == 403  # Another site cannot send the marker.
    assert "/api/guest" not in page.get("/openapi.json").json()["paths"]


def test_visitor_can_never_use_gemini(page, monkeypatch):
    monkeypatch.setattr("finrag.provider.generate", lambda *_: pytest.fail("Gemini was called."))
    assert guest(page, dict(ASK, cloud=True)).status_code == 422
    reply = guest(page, dict(question="What did Berger say about raw material prices in FY2026?"))
    assert reply.json()["status"] == "answered"


def test_visitors_have_their_own_limit(page, monkeypatch):
    monkeypatch.setattr(api, "respond", lambda *_, **__: dict(kind="none", answer="", results=[], sources=[], missing=[], context=None))
    codes = [guest(page, ASK, "8.8.8.8").status_code for _ in range(21)]
    assert codes == [200] * 20 + [429]
    # Invented addresses in front do not help, because the proxy appends the real one.
    assert guest(page, ASK, "1.1.1.1, 8.8.8.8").status_code == 429
    assert guest(page, ASK, "9.9.9.9").status_code == 200
    key = access.issue("program")
    assert page.post("/api/query", json=ASK, headers={"X-API-Key": key}).status_code == 200


def test_all_visitors_share_a_limit_and_leave_room_for_api_users(page, monkeypatch):
    monkeypatch.setattr(api, "respond", lambda *_, **__: dict(kind="none", answer="", results=[], sources=[], missing=[], context=None))
    for n in range(120):
        assert guest(page, ASK, f"8.8.{n}.8").status_code == 200
    assert guest(page, ASK, "9.9.9.9").status_code == 429
    monkeypatch.setattr(access, "windows", defaultdict(deque))
    assert all(access.guests.acquire(False) for _ in range(4))
    try:
        assert guest(page, ASK).status_code == 503
        assert page.post("/api/query", json=ASK, headers={"X-API-Key": access.issue("program")}).status_code == 200
    finally:
        access.guests.release(4)
    assert guest(page, ASK).status_code == 200


def test_old_visitors_are_forgotten(monkeypatch):
    now = access.monotonic()
    windows = defaultdict(deque, {(f"guest:{n}", "Question"): deque([now - 61]) for n in range(2001)})
    windows["account", "Cloud daily"] = deque([now - 61])
    monkeypatch.setattr(access, "windows", windows)
    access.admit_guest("guest:new")
    assert set(windows) == {("account", "Cloud daily"), ("guest:new", "Question"), ("global", "Web page")}


@pytest.mark.parametrize(
    "header, same_as",
    [("8.8.8.8", "8.8.8.8"), ("8.8.8.8, 10.0.0.4", "8.8.8.8"), ("nonsense, 8.8.8.8", "8.8.8.8"), ("", None), ("10.1.1.1", None)],
)
def test_visitor_address(header, same_as):
    who = lambda h: access.visitor(SimpleNamespace(headers={"x-forwarded-for": h}, client=SimpleNamespace(host="10.0.0.9")))  # noqa: E731
    assert who(header) == (who(same_as) if same_as else "guest:local") and "8.8" not in who(header)


def test_page_lists_match_the_engine():
    text = (paints.ROOT / "finrag/page.html").read_text(encoding="utf8")
    names = re.search(r"const COMPANIES = \{(.*?)\};", text, re.S)[1]
    assert set(re.findall(r"(\w+): \"", names)) == set(paints.NAMES)
    assert json.loads(re.search(r"const YEARS = (\[.*?\]);", text)[1]) == [2026, 2025, 2024, 2023, 2022]


def test_visitor_gets_suggestions_only_after_a_refusal(page, monkeypatch):
    refused = guest(page, dict(question="can shalimar pay its bills")).json()
    assert refused["status"] == "abstained" and refused["figures"] == []
    assert refused["suggestions"][0] == "Shalimar Paints current ratio in FY2026"
    assert guest(page, dict(question=refused["suggestions"][0])).json()["status"] == "answered"
    assert guest(page, ASK).json()["suggestions"] == []
    assert guest(page, dict(question="Shalimar profit FY2024")).json()["suggestions"] == []  # It already asks which profit.
    monkeypatch.setattr(api.suggest, "suggestions", lambda *_: (_ for _ in ()).throw(ValueError()))
    assert guest(page, dict(question="can shalimar pay its bills")).json()["suggestions"] == []


def test_history_lives_in_the_page_only(page):
    text = page.get("/").text
    assert not re.search(r"localStorage|sessionStorage|indexedDB|document\.cookie|caches\.|serviceWorker|BroadcastChannel", text)
    assert "History is deleted when you refresh or close this page." in text and "No conversations yet" in text
    assert "const LIMIT = 20;" in text
    assert "set-cookie" not in page.get("/").headers and "set-cookie" not in guest(page, ASK).headers
    assert re.findall(r'fetch\("([^"]+)"', text) == ["/api/guest"]  # Questions go out, the history never does.
