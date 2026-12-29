"""Authenticated REST and SSE interface for FinRAG."""

import base64
import hashlib
import json
import os
import re
from functools import lru_cache

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import access, conversation, filings
from .paints import ROOT, stamp
from .provider import ProviderError
from .research import BASE, URLS, catalog as load_catalog, read, source
from .research import ask as research

load_dotenv(ROOT / ".env")
app = FastAPI(title="FinRAG", version="3.0", docs_url=None, redoc_url=None, openapi_url=None)
UI = ROOT / "ui"  # Present only in a deployment bundle. Local use runs Next.js separately.


def ui_headers():
    """Allow only this page's own scripts. Next.js inlines its boot data, so hash those blocks."""
    scripts = {
        base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
        for page in UI.rglob("*.html")
        for body in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", page.read_text(encoding="utf8"), re.S)
    }
    # Hugging Face shows a Space inside its own site. Nothing else may frame the page.
    frames = "'self' https://huggingface.co" if os.getenv("SPACE_HOST") else "'none'"
    policy = (
        "default-src 'self'; script-src 'self' "
        + " ".join(f"'sha256-{s}'" for s in sorted(scripts))
        + "; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; "
        f"base-uri 'none'; form-action 'self'; frame-ancestors {frames}"
    )
    return [(b"content-security-policy", policy.encode()), (b"referrer-policy", b"same-origin")]


def hosts():
    """Exact hostnames only. The supported hosts announce theirs in the environment."""
    names = ["localhost", "127.0.0.1", "testserver"]
    for variable in ("FINRAG_ALLOWED_HOSTS", "SPACE_HOST", "RAILWAY_PUBLIC_DOMAIN", "RENDER_EXTERNAL_HOSTNAME"):
        names += [h.strip() for h in os.getenv(variable, "").split(",")]
    if os.getenv("RAILWAY_PROJECT_ID"):
        names.append("healthcheck.railway.app")
    return [h for h in names if h and "*" not in h]


app.add_middleware(
    access.Guard,
    ui_headers=ui_headers() if (UI / "index.html").is_file() else None,
    official={f"/api/reports/{key}/pdf": url for key, url in URLS.items()},
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts())


@app.get("/health")
def health():
    return {"status": "ok"}


def lookup(key):
    if key not in URLS:
        raise HTTPException(404, "Unknown paints report.")
    return BASE / "source" / (key + ".pdf")


class Login(BaseModel):
    username: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,39}$")
    key: str = Field(min_length=1, max_length=128)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    # Never echo submitted credentials or input bodies in a validation response.
    return JSONResponse(
        {"detail": "Invalid request. Check the fields and length."}, status_code=422
    )


@app.post("/api/session")
def session(body: Login, response: Response):
    return access.login(body.username, body.key, response)


@app.delete("/api/session")
def logout(request: Request, response: Response):
    with access.mutex:
        access.sessions.pop(access.digest(request.cookies.get(access.COOKIE, "")), None)
    access.set_session(response, "", 0)
    return {"authenticated": False}


@lru_cache(maxsize=35)
def _chunk_meta(key, modified):
    data = read(BASE / "chunks" / (key + ".json"))
    return data["sha256"], len(data["rows"])


@app.get("/api/reports")
def reports():
    available = []
    unavailable = 0
    cat = load_catalog() if (BASE / "catalog.json").exists() else {}
    for key in sorted(
        URLS,
        key=lambda k: (
            k.split("-")[0] if not k.startswith("asian") else "",
            -int(k[-4:]),
        ),
    ):
        try:
            meta = cat[key]
            chunk_path = BASE / "chunks" / (key + ".json")
            chunk_sha, chunk_count = _chunk_meta(key, stamp(chunk_path))
            if (
                not (lookup(key).exists() or filings.on_demand())
                or chunk_sha != meta["sha256"]
                or not (BASE / "embeddings" / (key + ".npy")).is_file()
            ):
                raise ValueError(key)
            available.append(
                dict(**meta, source=meta["url"], chunks=chunk_count)
            )
        except (ValueError, OSError, KeyError):
            unavailable += 1
    return dict(
        reports=available,
        unavailable=unavailable,
        signedIn=True,
        model=os.getenv("GEMINI_MODEL") if os.getenv("GEMINI_API_KEY") else None,
    )


@app.get("/api/reports/{key}/pdf")
def pdf(key: str):
    lookup(key)
    try:
        path = source(key) or filings.fetch(key)
    except (OSError, ValueError):
        raise HTTPException(503, "Source unavailable.")
    if path is None:
        # The issuer may refuse servers but accept readers. Browsers keep the #page part.
        return RedirectResponse(URLS[key], 302)
    if not path.is_file():
        raise HTTPException(503, "PDF unavailable. Contact the operator.")
    return FileResponse(
        path,
        media_type="application/pdf",
        headers={
            "Content-Security-Policy": "sandbox; default-src 'none'",
            "X-Content-Type-Options": "nosniff",
        },
    )


class Question(BaseModel):
    report: str
    compare: list[str] = Field(default_factory=list, max_length=34)
    question: str = Field(min_length=1, max_length=900)
    cloud: bool = False
    context: conversation.Scope | None = None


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
    for key in keys:
        lookup(key)
    if len(set(keys)) != len(keys):
        raise HTTPException(422, "Choose distinct reports.")
    if not body.question.strip():
        raise HTTPException(422, "Enter a question.")

    try:
        question, keys = conversation.resolve(body.question, keys, body.context)
    except ValueError:
        raise HTTPException(
            422, "Invalid research context. Start a new chat."
        ) from None
    if body.cloud:
        access.consume(access.owner.get(), "Cloud minute", 10)
        access.consume(access.owner.get(), "Cloud daily", 100, 86400)

    def stream():
        try:
            yield event("status", "Searching the report")
            result = research(question, keys, body.cloud)
            result["context"] = conversation.scope_for(question, keys, result)
            record(
                "answered"
                if any(s["cited"] for s in result["sources"])
                else "abstained"
            )
            yield event("answer", result)
        except ProviderError as exc:
            record("provider_failure")
            yield event("failure", str(exc))
        except ValueError:
            record("invalid")
            yield event("failure", "Check the question and model configuration.")
        except Exception as exc:
            access.log.warning("finrag internal_failure type=%s", type(exc).__name__)
            record("internal_failure")
            yield event(
                "failure",
                "The answer could not be verified. Retry or use another report.",
            )

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"},
    )


@app.get("/api/benchmark")
def benchmark():
    path = ROOT / "evaluation/results.json"
    return read(path) if path.exists() else []


if (UI / "index.html").is_file():
    # Mounted last, so API routes always win.
    app.mount("/", StaticFiles(directory=UI, html=True))
