"""Authenticated REST and SSE interface for FinRAG."""

from functools import lru_cache
import json
import os

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import access, conversation
from .index import ROOT
from .provider import ProviderError
from .research import BASE, URLS, catalog as load_catalog, read, source
from .research import ask as research

load_dotenv(ROOT / ".env")
app = FastAPI(title="FinRAG", version="3.0")
app.add_middleware(access.Guard)
_extra_hosts = [
    h.strip()
    for h in os.getenv("FINRAG_ALLOWED_HOSTS", "").split(",")
    if h.strip() and h.strip() != "*"
]
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    + (["api"] if os.getenv("FINRAG_CONTAINER") == "1" else [])
    + _extra_hosts,
)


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
    response.delete_cookie(access.COOKIE, path="/api")
    return {"authenticated": False}


@lru_cache(maxsize=35)
def _chunk_meta(key, stamp):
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
            chunk_sha, chunk_count = _chunk_meta(key, chunk_path.stat().st_mtime_ns)
            if (
                not lookup(key).exists()
                or chunk_sha != meta["sha256"]
                or not (BASE / "indexes" / (key + ".faiss")).is_file()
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
        path = source(key)
    except (OSError, ValueError):
        raise HTTPException(503, "Source unavailable.")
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
