"""Authenticated REST and SSE interface for FinRAG."""

import json
import subprocess
import tempfile
import sys
from time import monotonic, sleep
from zipfile import BadZipFile
import psutil
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from . import access
import os
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from threading import Lock

import numpy as np
import pymupdf
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .index import ROOT, Encoder, Report
from .provider import ProviderError
from .rag_chain import ask_reports

load_dotenv(ROOT / ".env")
app = FastAPI(title="FinRAG", version="2.0")
app.add_middleware(access.Guard)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
DATA = ROOT / "data"
LIBRARY = DATA / "library"
SOURCES = json.loads((ROOT / "scripts/reports.json").read_text())
SOURCES.update(json.loads((ROOT / "scripts/approved.json").read_text()))
UPLOADS = DATA / "uploads"
LIMIT = 25 * 1024 * 1024
lock = Lock()


@lru_cache(maxsize=1)
def encoder():
    return Encoder()


def upload_root():
    user = access.owner.get()
    if user is None:
        return UPLOADS
    return UPLOADS / access.digest(user)


def catalog():
    public = [("berkshire", "Berkshire Hathaway", DATA / "berkshire-2024.pdf", DATA / "berkshire.npz")]
    for key, (company, _) in SOURCES.items():
        public.append((key, company, LIBRARY / f"{key}.pdf", LIBRARY / f"{key}.npz"))
    for key, title, path, index in sorted(public, key=lambda item: (item[1], -int(item[2].stem[-4:]))):
        if path.exists() and index.exists():
            yield key, title, path, index
    if (DATA / "demo.npz").exists() and (ROOT / "examples/northstar.pdf").exists():
        yield "demo", "Northstar Tools", ROOT / "examples/northstar.pdf", DATA / "demo.npz"
    for meta in sorted(upload_root().glob("*.json")):
        try:
            title = json.loads(meta.read_bytes())["title"]
            if not isinstance(title, str):
                continue
        except (ValueError, KeyError, OSError, TypeError):
            continue
        yield (
            meta.stem,
            title,
            meta.with_suffix(".pdf"),
            meta.with_suffix(".npz"),
        )


def lookup(key):
    if len(key) > 80:
        raise HTTPException(422, "Invalid report ID.")
    if key in SOURCES or key == "berkshire":
        if key == "berkshire":
            return "Berkshire Hathaway", DATA / "berkshire-2024.pdf", DATA / "berkshire.npz"
        return SOURCES[key][0], LIBRARY / (key+".pdf"), LIBRARY / (key+".npz")
    for identifier, title, path, index in catalog():
        if identifier == key:
            return title, path, index
    raise HTTPException(404, "Report not found.")


@lru_cache(maxsize=12)
def snapshot(index, timestamp, metadata_timestamp):
    return Report(index, encoder())


def report(index):
    stem = "berkshire-2024" if index.stem == "berkshire" else index.stem
    meta = DATA / "metadata" / (stem + ".json")
    return snapshot(index, index.stat().st_mtime_ns, meta.stat().st_mtime_ns if meta.exists() else 0)


@lru_cache(maxsize=64)
def page_count(path, timestamp):
    with pymupdf.open(path) as doc:
        return len(doc)


@lru_cache(maxsize=128)
def counts(index, timestamp):
    # Listing the library must not load all embedding matrices or evict active indexes.
    with np.load(index, allow_pickle=False) as archive:
        m = json.loads(str(archive["metadata"]))
    return dict(
        tables=len(m["parents"]), chunks=len(m["rows"]), tableRows=sum(r["kind"] == "row" for r in m["rows"])
    )


def summary(key, title, path, index):
    if len(key) == 64:
        stats = json.loads(path.with_suffix(".json").read_bytes()).get("stats")
        if not stats or not index.is_file() or not path.is_file():
            raise ValueError("Missing upload snapshot")
        return dict(id=key, name=title, year=None, source=None, **stats)
    year = 2024 if key == "berkshire" else int(key[-4:]) if key in SOURCES else None
    url = (
        "https://www.berkshirehathaway.com/2024ar/2024ar.pdf"
        if key == "berkshire"
        else SOURCES[key][1]
        if key in SOURCES
        else None
    )
    return dict(
        id=key,
        name=title,
        year=year,
        source=url,
        pages=page_count(path, path.stat().st_mtime_ns),
        **counts(index, index.stat().st_mtime_ns),
    )



class Login(BaseModel):
    username: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,39}$")
    key: str = Field(min_length=1, max_length=128)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    # Never echo submitted credentials or input bodies in a validation response.
    return JSONResponse({"detail": "Invalid request. Check the fields and length."}, status_code=422)


@app.post("/api/session")
def session(body: Login, response: Response):
    return access.login(body.username, body.key, response)


@app.delete("/api/session")
def logout(request: Request, response: Response):
    with access.mutex:
        access.sessions.pop(access.digest(request.cookies.get(access.COOKIE, "")), None)
    response.delete_cookie(access.COOKIE, path="/api")
    return {"authenticated": False}


@app.get("/api/reports")
def reports():
    available = []
    unavailable = 0
    for row in catalog():
        try:
            available.append(summary(*row))
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, BadZipFile):
            unavailable += 1
    return dict(
        reports=available, unavailable=unavailable, signedIn=True,
        model=os.getenv("GEMINI_MODEL") if os.getenv("GEMINI_API_KEY") else None,
    )


@app.get("/api/reports/{key}/pdf")
def pdf(key: str):
    _, path, _ = lookup(key)
    if not path.is_file():
        raise HTTPException(503, "PDF unavailable. Contact the operator.")
    return FileResponse(path, media_type="application/pdf", headers={
        "Content-Security-Policy": "sandbox; default-src 'none'", "X-Content-Type-Options": "nosniff"})


def build(folder, key):
    # No credentials in the child environment. Use a separate low-privilege OS
    # account/container as well before accepting untrusted internet uploads.
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        "SYSTEMROOT", "PATH", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG", "LOCALAPPDATA"}}
    with subprocess.Popen([sys.executable, "-B", "-m", "finrag.ingest_worker", str(folder), key],
                          env=env, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
        end = monotonic() + 210
        child = psutil.Process(proc.pid)
        try:
            while proc.poll() is None:
                try:
                    # On Windows the venv executable can be a small launcher.
                    rss = child.memory_info().rss
                    for descendant in child.children(recursive=True):
                        try:
                            rss += descendant.memory_info().rss
                        except psutil.NoSuchProcess:
                            continue
                except psutil.NoSuchProcess:
                    break
                if monotonic() > end or rss > 1536 * 1024**2:
                    raise HTTPException(422, "PDF exceeded the indexing time or memory limit.")
                sleep(.1)
            if proc.wait():
                raise ValueError("PDF indexing failed")
        finally:
            if proc.poll() is None:
                try:
                    descendants = child.children(recursive=True)
                except psutil.NoSuchProcess:
                    descendants = []
                for descendant in reversed(descendants):
                    try:
                        descendant.kill()
                    except psutil.NoSuchProcess:
                        pass
                proc.kill()
                proc.wait()
                psutil.wait_procs(descendants, timeout=3)
    return json.loads((folder / "stats.json").read_bytes())


@app.post("/api/reports", status_code=201)
def upload(file: UploadFile):
    content = file.file.read(LIMIT + 1)
    if len(content) > LIMIT:
        raise HTTPException(413, "Choose a PDF smaller than 25 MB.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(422, "Choose a PDF file.")
    key = sha256(content).hexdigest()
    base = upload_root()
    base.mkdir(parents=True, exist_ok=True)
    meta = base / (key + ".json")
    title = Path(file.filename or "Report.pdf").stem[:100]
    if not lock.acquire(timeout=1):
        raise HTTPException(503, "Another upload is being processed. Retry later.")
    try:
        if meta.exists():
            return summary(key, *lookup(key))
        if len(list(base.glob("*.json"))) >= 20:
            raise HTTPException(429, "Report storage limit reached. Contact the operator.")
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            folder = Path(tmp)
            (folder / (key + ".pdf")).write_bytes(content)
            stats = build(folder, key)
            used = sum(p.stat().st_size for p in base.iterdir() if p.is_file())
            if used + sum(p.stat().st_size for p in folder.iterdir()) > 512 * 1024**2:
                raise HTTPException(413, "Report storage quota exceeded.")
            (folder / meta.name).write_text(json.dumps(dict(title=title, stats=stats)))
            for suffix in (".pdf", ".npz", ".json"):
                os.replace(folder / (key + suffix), base / (key + suffix))
        return summary(key, title, meta.with_suffix(".pdf"), meta.with_suffix(".npz"))
    except HTTPException:
        raise
    except (OSError, ValueError, RuntimeError, psutil.Error) as exc:
        raise HTTPException(422, "Could not index PDF. Use an unlocked, searchable PDF up to 250 pages.") from exc
    finally:
        lock.release()


class Question(BaseModel):
    report: str
    compare: list[str] = Field(default_factory=list, max_length=3)
    question: str = Field(min_length=1, max_length=900)
    cloud: bool = False


@lru_cache(maxsize=128)
def pdf_digest(path, modified):
    return sha256(path.read_bytes()).hexdigest()


def record(kind):
    with access.mutex:
        access.counts[kind] += 1
    access.log.info("finrag outcome=%s", kind)


def event(kind, value):
    return f"event: {kind}\ndata: {json.dumps(value)}\n\n"


@app.post("/api/ask")
def ask(body: Question, x_finrag: str = Header()):
    if x_finrag != "1":
        raise HTTPException(403)
    keys = [body.report, *body.compare]
    selections = [(key, *lookup(key)) for key in keys]
    if len(set(keys)) != len(keys) or (
        body.compare and any(k != "berkshire" and k not in SOURCES for k in keys)
    ):
        raise HTTPException(422, "Choose distinct public reports.")
    if not body.question.strip():
        raise HTTPException(422, "Enter a question.")

    if body.cloud:
        if any(k not in SOURCES and k != "berkshire" for k in keys):
            raise HTTPException(403, "Cloud generation is limited to public filings.")
        access.consume(access.owner.get(), "Cloud minute", 10)
        access.consume(access.owner.get(), "Cloud daily", 100, 86400)

    def stream():
        try:
            yield event("status", "Searching the report")
            selected = []
            for k, title, path, idx in selections:
                current = report(idx)
                if (k in SOURCES or k == "berkshire") and not current.data:
                    raise ValueError("Missing financial metadata")
                if current.meta["sha256"] != pdf_digest(path, path.stat().st_mtime_ns):
                    raise ValueError("Source mismatch")
                selected.append((k, title, path, current))
        except Exception:
            record("snapshot_failure")
            yield event("failure", "Report index or source unavailable. Choose another report or contact the operator.")
            return
        try:
            yield event("status", "Checking cited passages" if not body.cloud else "Generating with Gemini")
            result = ask_reports(body.question, selected, body.cloud)
            record("answered" if any(s["cited"] for s in result["sources"]) else "abstained")
            yield event("answer", result)
        except ProviderError as exc:
            record("provider_failure")
            yield event("failure", str(exc))
        except ValueError:
            record("invalid")
            yield event("failure", "Check the question and model configuration.")
        except Exception:
            record("internal_failure")
            yield event("failure", "The answer could not be verified. Retry or use another report.")

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@app.get("/api/benchmark")
def benchmark():
    return json.loads((ROOT / "evaluation/v2.json").read_text(encoding="utf-8"))
