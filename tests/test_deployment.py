"""Regression checks for deployment readiness fixes (health probe & allowed hosts)."""

import importlib
import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from finrag import access, api


def test_health_endpoint_unauthenticated_and_minimal(monkeypatch, tmp_path):
    monkeypatch.setattr(access, "ACCOUNTS", tmp_path / "empty")
    with TestClient(api.app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json() == {"status": "ok"}
        assert res.headers["x-content-type-options"] == "nosniff"
        assert "no-store" in res.headers["cache-control"]
        # Health bypass must not expose protected routes or allow POST /health.
        assert client.get("/api/reports").status_code == 401
        assert client.post("/health").status_code == 403


def test_allowed_hosts_env_supports_hosted_domain_and_ignores_wildcard():
    with patch.dict(os.environ, {"FINRAG_ALLOWED_HOSTS": "finrag-api.example.com, *"}):
        reloaded = importlib.reload(api)
        try:
            with TestClient(reloaded.app, base_url="http://finrag-api.example.com") as client:
                assert client.get("/health").status_code == 200
            with TestClient(reloaded.app, base_url="http://evil.example.org") as client:
                assert client.get("/health").status_code == 400
        finally:
            os.environ.pop("FINRAG_ALLOWED_HOSTS", None)
            importlib.reload(api)
