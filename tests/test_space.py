"""The Hugging Face entry point, started the way the Space starts it."""

import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from finrag import access
from finrag.paints import ROOT

pytest.importorskip("gradio")
pytest.importorskip("spaces")


def get(url, key=None, body=None):
    headers = {"Content-Type": "application/json", **({"X-API-Key": key} if key else {})}
    request = urllib.request.Request(url, json.dumps(body).encode() if body else None, headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


@pytest.fixture
def key(monkeypatch, tmp_path):
    monkeypatch.setattr(access, "ACCOUNTS", tmp_path / "accounts")
    return access.issue("space")


@pytest.fixture
def start(key):
    """Run space/app.py on port 7860, as Hugging Face does, and stop it afterwards."""
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", 7860)) == 0:
            pytest.skip("Port 7860 is in use.")
    running = []

    def run(**extra):
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("GEMINI_", "SPACE", "FINRAG_"))}
        env = dict(clean, PYTHONPATH=str(ROOT), FINRAG_ACCOUNTS=access.export(), GEMINI_API_KEY="", **extra)
        running.append(subprocess.Popen([sys.executable, str(ROOT / "space/app.py")], cwd=ROOT, env=env))
        for _ in range(120):
            assert running[0].poll() is None, "The Space stopped while starting."
            try:
                return get("http://127.0.0.1:7860/ready")
            except OSError:
                time.sleep(0.5)
        raise AssertionError("The Space did not start.")

    yield run
    for process in running:
        process.terminate()
        process.wait(20)


def answers(key):
    url = "http://127.0.0.1:7860"
    ask = dict(question="Asian Paints EBITDA growth FY2025")
    assert get(url + "/health")[0] == 200 and get(url + "/docs")[0] == 200
    assert get(url + "/api/query", body=ask)[0] == 403 and get(url + "/api/query", "wrong", ask)[0] == 401
    status, body = get(url + "/")
    assert status == 200 and b"<h1>Ask about India" in body
    status, body = get(url + "/api/query", key, ask)
    first = json.loads(body)
    assert status == 200 and first["figures"][0]["value"].startswith("-24.3816")
    follow = dict(question="What about FY2026?", context=first["context"])
    assert json.loads(get(url + "/api/query", key, follow)[1])["figures"][0]["report"] == "asian-2026"
    # Gradio's own routes stay behind the same key.
    for path in ("/gradio/", "/gradio/config", "/gradio/gradio_api/info", "/config", "/gradio/gradio_api/file=README.md"):
        assert get(url + path)[0] == 401
    assert get(url + "/gradio/config", key)[0] == 200


def test_space_serves_the_same_api(start, key):
    status, body = start()
    assert status == 200 and json.loads(body) == {"ready": True, "reports": 35, "model": True}
    answers(key)


@pytest.mark.skipif(sys.platform != "linux", reason="ZeroGPU runs on Linux only.")
def test_space_reports_to_zerogpu_without_a_gpu_function(start, key):
    """A stand-in for the ZeroGPU device service. The Space must report its start and never ask for a GPU."""
    calls = []

    class Device(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append(self.path)
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_GET = do_POST

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Device)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        status, _ = start(SPACES_ZERO_GPU="true", SPACES_ZERO_DEVICE_API_URL=f"http://127.0.0.1:{server.server_port}")
        assert status == 200
        answers(key)
        assert [path.split("?")[0].rstrip("/").split("/")[-1] for path in calls] == ["startup-report"]
    finally:
        server.shutdown()


def test_metadata_matches_the_pinned_packages():
    yaml = pytest.importorskip("yaml")
    meta = yaml.safe_load((ROOT / "space/README.md").read_text(encoding="utf8").split("---")[1])
    assert meta["sdk"] == "gradio" and meta["app_file"] == "app.py" and meta["python_version"] == "3.12"
    assert f"gradio=={meta['sdk_version']}\n" in Path(ROOT / "requirements.lock").read_text()
    assert len(meta["short_description"]) <= 60
    pins = (ROOT / "space/requirements.txt").read_text()
    assert "pydantic==2.12.5" in pins and "gradio==" not in pins and "torch" not in pins
