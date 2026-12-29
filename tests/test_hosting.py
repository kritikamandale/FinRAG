"""Single-container hosting: accounts, hostnames, public page boundary and packed evidence."""

import gzip
import hashlib
import importlib
import json
import os
import subprocess
import sys
from collections import defaultdict, deque

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from finrag import access, api, filings, paints
from finrag.encoder import FlatIndex
from finrag.research import ask

MARK = {"X-Finrag": "1"}


@pytest.fixture
def accounts(monkeypatch, tmp_path):
    monkeypatch.setattr(access, "ACCOUNTS", tmp_path / "accounts")
    monkeypatch.setattr(access, "windows", defaultdict(deque))


def test_environment_accounts(accounts, monkeypatch, tmp_path):
    key = access.issue("hosted")
    value = access.export()
    assert key not in value and "hosted" not in value
    monkeypatch.setattr(access, "ACCOUNTS", tmp_path / "none")
    client = TestClient(api.app, headers=MARK)
    login = dict(username="hosted", key=key)
    assert client.post("/api/session", json=login).status_code == 401
    monkeypatch.setenv("FINRAG_ACCOUNTS", f"broken,a:b, {value}")
    assert client.post("/api/session", json=dict(login, key="wrong")).status_code == 401
    assert client.post("/api/session", json=login).status_code == 200
    assert client.get("/api/benchmark").status_code == 200
    monkeypatch.setenv("FINRAG_ACCOUNTS", "")
    assert client.get("/api/benchmark").status_code == 401


def test_failed_logins_cannot_lock_out_a_valid_user(accounts):
    key = access.issue("valid")
    client = TestClient(api.app, headers=MARK)
    codes = [client.post("/api/session", json=dict(username="nobody", key="x")).status_code for _ in range(22)]
    assert codes[:20] == [401] * 20 and codes[20:] == [429] * 2
    assert client.post("/api/session", json=dict(username="valid", key=key)).status_code == 200


def test_sign_out_needs_marker_and_schema_is_closed(accounts):
    client = TestClient(api.app)
    login = dict(username="valid", key=access.issue("valid"))
    assert client.post("/api/session", json=login, headers=MARK).status_code == 200
    assert client.delete("/api/session").status_code == 403
    assert client.get("/api/benchmark").status_code == 200
    assert not any(getattr(r, "path", "") in ("/docs", "/redoc", "/openapi.json") for r in api.app.routes)


def test_cookie_works_inside_the_hugging_face_page(accounts, monkeypatch):
    login = dict(username="valid", key=access.issue("valid"))
    client = TestClient(api.app, base_url="https://testserver", headers=MARK)
    direct = client.post("/api/session", json=login).headers["set-cookie"].lower()
    assert "samesite=strict" in direct and "partitioned" not in direct and "httponly" in direct
    monkeypatch.setenv("SPACE_HOST", "me-finrag.hf.space")
    embedded = client.post("/api/session", json=login).headers["set-cookie"].lower()
    assert all(part in embedded for part in ("samesite=none", "secure", "partitioned", "httponly", "path=/api"))
    cleared = client.delete("/api/session").headers["set-cookie"].lower()
    assert "max-age=0" in cleared and "partitioned" in cleared
    assert client.get("/api/benchmark").status_code == 401


def test_signed_out_pdf_link_opens_the_official_report_only_on_hugging_face(accounts, monkeypatch):
    client = TestClient(api.app, follow_redirects=False)
    path = "/api/reports/asian-2026/pdf"
    assert client.get(path).status_code == 401
    monkeypatch.setenv("SPACE_HOST", "me-finrag.hf.space")
    response = client.get(path)
    assert response.status_code == 302 and response.headers["location"] == filings.URLS["asian-2026"]
    for other in ("/api/reports", "/api/benchmark", "/api/reports/unknown/pdf"):
        assert client.get(other).status_code == 401


def test_platform_hostnames(monkeypatch):
    for name in ("FINRAG_ALLOWED_HOSTS", "SPACE_HOST", "RAILWAY_PUBLIC_DOMAIN", "RAILWAY_PROJECT_ID", "RENDER_EXTERNAL_HOSTNAME"):
        monkeypatch.delenv(name, raising=False)
    assert api.hosts() == ["localhost", "127.0.0.1", "testserver"]
    monkeypatch.setenv("SPACE_HOST", "me-finrag.hf.space,paint.example.com")
    monkeypatch.setenv("RAILWAY_PUBLIC_DOMAIN", "finrag.up.railway.app")
    monkeypatch.setenv("RAILWAY_PROJECT_ID", "p")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "finrag.onrender.com")
    monkeypatch.setenv("FINRAG_ALLOWED_HOSTS", "*, *.example.org")
    assert api.hosts()[3:] == [
        "me-finrag.hf.space", "paint.example.com", "finrag.up.railway.app",
        "finrag.onrender.com", "healthcheck.railway.app",
    ]


def test_page_is_public_and_api_is_not(accounts, monkeypatch, tmp_path):
    (tmp_path / "ui/_next/static").mkdir(parents=True)
    (tmp_path / "ui/index.html").write_text("<script>boot()</script><script src='/_next/static/a.js'></script>")
    (tmp_path / "ui/_next/static/a.js").write_text("1")
    (tmp_path / "secret.txt").write_text("private")
    original = paints.ROOT
    monkeypatch.setattr(paints, "ROOT", tmp_path)
    try:
        client = TestClient(importlib.reload(api).app)
        home = client.get("/")
        assert home.status_code == 200 and "boot()" in home.text
        policy = home.headers["content-security-policy"]
        assert policy.count("'sha256-") == 1 and "frame-ancestors 'none'" in policy
        assert "script-src 'self' 'unsafe" not in policy
        assert "immutable" in client.get("/_next/static/a.js").headers["cache-control"]
        for path in ("/api/reports", "/api/benchmark", "/api/reports/asian-2026/pdf", "/api/nothing"):
            assert client.get(path).status_code == 401
        for path in ("//api/reports", "/API/reports", "/..%2fsecret.txt", "/%2e%2e/secret.txt", "/docs", "/openapi.json"):
            assert client.get(path).status_code == 404
        assert client.post("/", headers=MARK, json={}).status_code == 401
        assert client.get("/health").json() == {"status": "ok"}
    finally:
        monkeypatch.setattr(paints, "ROOT", original)
        importlib.reload(api)


def test_packed_evidence_reads_like_the_original(tmp_path):
    plain, packed = tmp_path / "a.json", tmp_path / "b.json"
    plain.write_text(json.dumps({"x": "₹"}), encoding="utf8")
    (tmp_path / "b.json.gz").write_bytes(gzip.compress(plain.read_bytes()))
    assert paints.read(packed) == paints.read(plain)
    assert paints.digest(packed) == paints.digest(plain)
    assert paints.stamp(packed) > 0
    with pytest.raises(FileNotFoundError):
        paints.read(tmp_path / "c.json")


def test_flat_index_is_exact():
    rng = np.random.default_rng(0)
    matrix = rng.normal(size=(200, 8)).astype("float32")
    scores, ids = FlatIndex(matrix).search(matrix[:3], 200)
    assert [list(r) for r in ids] == [sorted(range(200), key=lambda i: -s[i]) for s in matrix[:3] @ matrix.T]
    assert (np.diff(scores, axis=1) <= 0).all()


def test_app_starts_without_build_tools():
    code = (
        "import sys\n"
        "for m in ('pymupdf','pdfplumber','PIL','faiss','pypdfium2','langchain_text_splitters','huggingface_hub'): sys.modules[m]=None\n"
        "import finrag.api\nfrom finrag.research import ask\n"
        "assert ask('What risks were disclosed?',['asian-2026'])['sources']"
    )
    subprocess.run([sys.executable, "-c", code], cwd=paints.ROOT, check=True)


@pytest.mark.parametrize(
    "question", ["What was EBITDA growth in FY2025", "What was the percentage movement in EBITDA FY2025", "PAT yoy"]
)
def test_growth_question_never_returns_the_plain_amount(question):
    answer = ask(question, ["asian-2025"])
    assert not answer["results"] and "two fiscal years" in answer["answer"]


def test_two_year_change_still_answers():
    answer = ask("EBITDA growth FY2024 to FY2025", ["asian-2025"])
    assert [r["value"] for r in answer["results"]] == ["8405.94", "6356.43"]
    assert "-2,049.5100 INR crore" in answer["answer"]


@pytest.fixture
def issuer(accounts, monkeypatch, tmp_path):
    """A slim deployment whose only report comes from a stand-in issuer site."""
    site = dict(body=b"%PDF-official", status=200, calls=0)

    def respond(request):
        site["calls"] += 1
        assert str(request.url) == filings.URLS["asian-2026"]
        return httpx.Response(site["status"], content=site["body"])

    def stream(method, url, **options):
        options.pop("follow_redirects"), options.pop("timeout")
        return httpx.Client(transport=httpx.MockTransport(respond)).stream(method, url, **options)

    monkeypatch.setattr(filings.httpx, "stream", stream)
    monkeypatch.setattr(filings, "CACHE", tmp_path / "cache")
    monkeypatch.setitem(filings.PIN, "asian-2026", hashlib.sha256(site["body"]).hexdigest())
    monkeypatch.setattr(api, "source", lambda key: None)
    client = TestClient(api.app, headers=MARK, follow_redirects=False)
    client.post("/api/session", json=dict(username="valid", key=access.issue("valid")))
    return site, lambda: client.get("/api/reports/asian-2026/pdf")


def test_render_sends_readers_to_the_official_link(issuer, monkeypatch):
    site, get = issuer
    monkeypatch.setenv("RENDER", "true")
    response = get()
    assert response.status_code == 302 and response.headers["location"] == filings.URLS["asian-2026"]
    assert site["calls"] == 0


def test_official_pdf_is_verified_and_kept(issuer):
    site, get = issuer
    assert [get().content for _ in range(2)] == [site["body"]] * 2
    assert site["calls"] == 1


def test_changed_pdf_is_never_served(issuer):
    site, get = issuer
    site["body"] = b"%PDF-replaced"
    assert get().status_code == 503
    assert not list(filings.CACHE.iterdir())


@pytest.mark.parametrize("problem", ["error page", "too slow", "queue"])
def test_unreachable_issuer_falls_back_to_the_official_link(issuer, monkeypatch, problem):
    site, get = issuer
    if problem == "error page":
        site["status"] = 502
    else:
        monkeypatch.setattr(filings, "SECONDS", -1 if problem == "too slow" else 0.05)
    if problem == "too slow":
        monkeypatch.setattr(filings, "lock", type("Free", (), dict(acquire=lambda s, timeout: True, release=lambda s: None))())
    if problem == "queue":
        filings.lock.acquire()
    try:
        response = get()
    finally:
        if problem == "queue":
            filings.lock.release()
    assert response.status_code == 302
    assert response.headers["location"] == filings.URLS["asian-2026"]


def test_pdf_cache_stays_within_its_limit(issuer, monkeypatch):
    site, get = issuer
    monkeypatch.setattr(filings, "LIMIT", 40)
    filings.CACHE.mkdir()
    for age, name in enumerate(("old", "older")):
        path = filings.CACHE / f"{name}.pdf"
        path.write_bytes(b"x" * 20)
        os.utime(path, (1000 - age, 1000 - age))
    assert get().status_code == 200
    assert sorted(p.stem for p in filings.CACHE.glob("*.pdf")) == ["asian-2026", "old"]
