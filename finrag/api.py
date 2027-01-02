"""Authenticated REST and SSE interface for FinRAG, plus a small web page for hosts that switch it on."""

import base64
import hashlib
import json
import os
import re
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import access, conversation, filings, suggest
from .encoder import MODEL
from .paints import NAMES, ROOT, stamp
from .provider import ProviderError
from .research import BASE, URLS, catalog as load_catalog, read, source
from .research import ask as research

load_dotenv(ROOT / ".env")

ABOUT = """
Answers questions about the annual reports of seven listed Indian paint companies, FY2022 to FY2026.
Figures are copied or calculated from the filings with page citations. A question that the
evidence cannot support gets an explanation instead of a figure.

**Sign in.** Send your login key in the `X-API-Key` header, or as `Authorization: Bearer <key>`.
Choose **Authorize** on this page to try the endpoints. Browser apps can use `POST /api/session` instead.

**Follow-ups.** Return the `context` of an answer with the next question, for example "What about FY2026?".
"""
SWAGGER = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.36.0/"
START = "SwaggerUIBundle({url: 'openapi.json', dom_id: '#docs', deepLinking: true, persistAuthorization: false})"
DOCS_PAGE = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FinRAG API</title>
<link rel="stylesheet" href="{SWAGGER}swagger-ui.css" crossorigin="anonymous"
 integrity="sha384-z/AtSaOHGn5MJ5auAHXUypohywlIWLBZo1jeGmhdpVIbCnFhxAH92cwdV41oyINc">
</head>
<body>
<div id="docs"></div>
<noscript>This page needs JavaScript. The same description is at openapi.json.</noscript>
<script src="{SWAGGER}swagger-ui-bundle.js" crossorigin="anonymous"
 integrity="sha384-fUpRgC19yPykTqzdrUbdAg8NTiu16NEKf9U12J+IJWCg8/1mEI8f2+PEIz60Wyd+"></script>
<script>{START}</script>
</body>
</html>
"""


GUEST = "/api/guest"  # The web page asks here. No key, no Gemini, and limits per visitor.


def documented():
    return os.getenv("FINRAG_DOCS", "1") != "0"


@lru_cache(maxsize=1)
def web_page():
    """The page for people without a key, or nothing unless FINRAG_PAGE is 1."""
    if os.getenv("FINRAG_PAGE") != "1":
        return None
    return Path(__file__).with_name("page.html").read_text(encoding="utf8")


def inline_hash(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


def page_policy(page, frames):
    """Only the page's own script and style run, and it can talk to this server alone."""
    style, script = (page.split(f"<{tag}>", 1)[1].split(f"</{tag}>", 1)[0] for tag in ("style", "script"))
    return (
        f"default-src 'none'; script-src {inline_hash(script)}; style-src {inline_hash(style)}; connect-src 'self'; "
        f"img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors {frames}"
    )


def public_paths():
    """Pages that need no account, with their own security headers."""
    paths = {"/health": [], "/ready": [], "/": []}
    # Hugging Face shows a Space inside its own site. Nothing else may frame a page.
    frames = "'self' https://huggingface.co" if os.getenv("SPACE_HOST") else "'none'"
    if page := web_page():
        policy = page_policy(page, frames)
        paths["/"] = [(b"content-security-policy", policy.encode()), (b"referrer-policy", b"same-origin")]
    if documented():
        policy = (
            f"default-src 'none'; script-src {inline_hash(START)} {SWAGGER}; style-src 'unsafe-inline' {SWAGGER}; "
            f"img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors {frames}"
        )
        paths["/openapi.json"] = []
        paths["/docs"] = [(b"content-security-policy", policy.encode()), (b"referrer-policy", b"same-origin")]
    return paths


@asynccontextmanager
async def lifespan(_):
    state = readiness()
    access.log.info("finrag ready=%s reports=%d", state["ready"], state["reports"])
    yield


app = FastAPI(
    title="FinRAG",
    version="4.0",
    description=ABOUT,
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url="/openapi.json" if documented() else None,
)
# The Guard checks the key. This only describes it in the API documentation.
KEY = [Depends(APIKeyHeader(name="X-API-Key", auto_error=False, description="Your FinRAG login key"))]


def hosts():
    """Exact hostnames only. Hugging Face announces the Space's own in SPACE_HOST."""
    names = ["localhost", "127.0.0.1", "testserver"]
    for variable in ("FINRAG_ALLOWED_HOSTS", "SPACE_HOST"):
        names += [h.strip() for h in os.getenv(variable, "").split(",")]
    return [h for h in names if h and "*" not in h]


def origins():
    """Web apps on other sites that may call the API with a key. Exact https origins only."""
    values = (o.strip().rstrip("/") for o in os.getenv("FINRAG_CORS_ORIGINS", "").split(","))
    return [o for o in values if o.startswith(("https://", "http://localhost", "http://127.0.0.1")) and "*" not in o]


app.add_middleware(
    access.Guard,
    public=public_paths(),
    official={f"/api/reports/{key}/pdf": url for key, url in URLS.items()},
    open_to_guests=(GUEST,) if web_page() else (),
)
if origins():
    # No cookies across sites. Those callers send an API key.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-API-Key", "X-Finrag"],
        expose_headers=["Retry-After", "X-Request-Id"],
    )
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts())


@app.get("/", include_in_schema=False)
def home():
    if web_page():
        return HTMLResponse(web_page())
    if documented():
        return RedirectResponse("docs", 307)
    return {"name": "FinRAG", "version": app.version}


if documented():

    @app.get("/docs", include_in_schema=False)
    def docs():
        return HTMLResponse(DOCS_PAGE)


@app.get("/health", tags=["Status"], summary="The process is running")
def health():
    return {"status": "ok"}


def readiness():
    """Whether the evidence and the embedding model are in place. Reads no file contents."""
    folders = dict(chunks=".json", facts=".json", text=".json", embeddings=".npy")

    def present(key):
        paths = [BASE / folder / (key + suffix) for folder, suffix in folders.items()]
        return all(p.is_file() or p.with_name(p.name + ".gz").is_file() for p in paths)

    count = sum(map(present, URLS)) if (BASE / "catalog.json").is_file() else 0
    # The second model checks whether a passage answers the question.
    files = [folder / name for folder in (MODEL, MODEL / "reranker") for name in ("model_quantized.onnx", "tokenizer.json")]
    model = all(f.is_file() for f in files)
    return dict(ready=count == len(URLS) and model, reports=count, model=model)


@app.get("/ready", tags=["Status"], summary="The evidence and model files are in place")
def ready(response: Response):
    state = readiness()
    response.status_code = 200 if state["ready"] else 503
    return state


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


@app.post("/api/session", tags=["Browser session"], summary="Sign in with a cookie")
def session(body: Login, response: Response):
    return access.login(body.username, body.key, response)


@app.delete("/api/session", tags=["Browser session"], summary="Sign out")
def logout(request: Request, response: Response):
    with access.mutex:
        access.sessions.pop(access.digest(request.cookies.get(access.COOKIE, "")), None)
    access.set_session(response, "", 0)
    return {"authenticated": False}


@lru_cache(maxsize=35)
def _chunk_meta(key, modified):
    data = read(BASE / "chunks" / (key + ".json"))
    return data["sha256"], len(data["rows"])


@app.get("/api/reports", tags=["Reports"], summary="List the covered annual reports", dependencies=KEY)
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


@app.get(
    "/api/reports/{key}/pdf",
    tags=["Reports"],
    summary="Open the official report PDF",
    dependencies=KEY,
    response_class=FileResponse,
)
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


LATEST = [f"{issuer}-2026" for issuer in NAMES]


class Query(BaseModel):
    question: str = Field(min_length=1, max_length=900, examples=["Berger EBITDA growth in FY2025"])
    reports: list[Annotated[str, Field(max_length=40)]] = Field(
        default=LATEST,
        min_length=1,
        max_length=35,
        description="Report keys such as asian-2025. Companies and years named in the question take precedence.",
    )
    cloud: bool = Field(False, description="Let Gemini pick the exact quotation. Figures never use it.")
    context: conversation.Scope | None = Field(None, description="The context of the previous answer, for follow-ups.")


class Citation(BaseModel):
    report: str
    company: str
    page: int = Field(description="PDF page number")
    section: str | None = None
    basis: str
    text: str = Field(description="Exact text from the filing")
    url: str = Field(description="The page in the official PDF")


class Figure(BaseModel):
    report: str
    metric: str
    value: str = Field(description="Exact decimal as text")
    unit: str
    basis: str
    formula: str | None = None
    definition: str | None = None
    citations: list[Citation]


class Answer(BaseModel):
    status: Literal["answered", "abstained"]
    kind: str = Field(description="row for figures, passage for excerpts, mixed for both, none for no answer")
    answer: str
    figures: list[Figure]
    citations: list[Citation]
    missing: list[str]
    context: conversation.Scope | None = None
    read_as: str | None = Field(None, description="The question after a spelling correction, when one was needed")
    suggestions: list[str] = Field(default_factory=list, description="After a refusal, similar questions that have an answer")


def record(kind):
    with access.mutex:
        access.counts[kind] += 1
    access.log.info("finrag outcome=%s", kind)


def event(kind, value):
    return f"event: {kind}\ndata: {json.dumps(value)}\n\n"


def prepare(text, keys, context, cloud):
    """Validate a request and resolve a follow-up. Raises HTTPException only."""
    for key in keys:
        lookup(key)
    if len(set(keys)) != len(keys):
        raise HTTPException(422, "Choose distinct reports.")
    if not text.strip():
        raise HTTPException(422, "Enter a question.")
    try:
        question, keys = conversation.resolve(text, keys, context)
    except ValueError:
        raise HTTPException(422, "Invalid research context. Start a new chat.") from None
    if cloud:
        access.consume(access.owner.get(), "Cloud minute", 10)
        access.consume(access.owner.get(), "Cloud daily", 100, 86400)
    return question, keys


class Failure(Exception):
    def __init__(self, status, detail):
        self.status, self.detail = status, detail


# These refusals already ask for exactly one missing detail.
PRECISE = re.compile(r"Which profit|Say whether|Choose one|Choose a fiscal year|Name the fiscal year")


def propose(question, context):
    """Questions close in meaning that have an answer. A problem here never spoils the reply."""
    try:
        return suggest.suggestions(question, lambda q: research(q, LATEST, False), context)
    except (ValueError, OSError) as exc:
        access.log.warning("finrag suggestions_failed type=%s", type(exc).__name__)
        return []


def respond(question, keys, cloud, asked=None):
    """Answer once. Every failure becomes a safe message without internal details.

    asked holds the question as typed, its reports and its context. Without a figure, it is then read
    a second time with the spelling corrected.
    """
    try:
        result = research(question, keys, cloud)
        if asked and not result["results"]:
            second = conversation.reconsider(*asked, lambda q, k: research(q, k, cloud), result)
            if second:
                question, keys, result = second
        if asked and not result["sources"] and not PRECISE.search(result["answer"]):
            result["suggestions"] = propose(asked[0], asked[2])
        result["context"] = conversation.scope_for(question, keys, result)
    except ProviderError as exc:
        record("provider_failure")
        raise Failure(429 if exc.code == 429 else 502, str(exc)) from None
    except ValueError:
        record("invalid")
        raise Failure(422, "Check the question and model configuration.") from None
    except Exception as exc:
        access.log.warning("finrag internal_failure type=%s", type(exc).__name__)
        record("internal_failure")
        raise Failure(500, "The answer could not be verified. Retry or use another report.") from None
    record("answered" if any(s["cited"] for s in result["sources"]) else "abstained")
    return result


def citation(row):
    return dict(
        report=row["report"],
        company=row["company"],
        page=row["page"],
        section=row.get("section"),
        basis=row["basis"],
        text=row["text"],
        url=f"{URLS[row['report']]}#page={row['page']}",
    )


def distinct(rows):
    return list({(c["report"], c["page"], c["text"]): c for c in map(citation, rows)}.values())


@app.post(
    "/api/query",
    tags=["Questions"],
    summary="Ask a question and get one JSON answer",
    dependencies=KEY,
    response_model=Answer,
)
def query(body: Query):
    question, keys = prepare(body.question, body.reports, body.context, body.cloud)
    try:
        result = respond(question, keys, body.cloud, (body.question, body.reports, body.context))
    except Failure as failure:
        raise HTTPException(failure.status, failure.detail) from None
    return shaped(result)


def shaped(result):
    """The JSON answer of both question endpoints."""
    fields = ("report", "metric", "value", "unit", "basis", "formula")
    return dict(
        status="answered" if result["sources"] else "abstained",
        kind=result["kind"],
        answer=result["answer"],
        figures=[
            dict({k: r[k] for k in fields}, definition=r.get("definition"), citations=distinct(r["inputs"]))
            for r in result["results"]
        ],
        citations=distinct(result["sources"]),
        missing=result["missing"],
        context=result["context"],
        read_as=result.get("read_as"),
        suggestions=result.get("suggestions", []),
    )


class GuestQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=400)
    context: conversation.Scope | None = None


if web_page():

    @app.post(GUEST, include_in_schema=False, response_model=Answer)
    def guest(body: GuestQuery):
        question, keys = prepare(body.question, LATEST, body.context, cloud=False)
        try:
            return shaped(respond(question, keys, False, (body.question, LATEST, body.context)))
        except Failure as failure:
            raise HTTPException(failure.status, failure.detail) from None


@app.post(
    "/api/ask",
    tags=["Questions"],
    summary="Ask a question over server-sent events",
    dependencies=KEY,
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}, "description": "status, then answer or failure"}},
)
def ask(body: Question):
    question, keys = prepare(body.question, [body.report, *body.compare], body.context, body.cloud)

    def stream():
        yield event("status", "Searching the report")
        try:
            asked = body.question, [body.report, *body.compare], body.context
            yield event("answer", respond(question, keys, body.cloud, asked))
        except Failure as failure:
            yield event("failure", failure.detail)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"},
    )


@app.get("/api/benchmark", tags=["Reports"], summary="Results of the regression evaluation", dependencies=KEY)
def benchmark():
    path = ROOT / "evaluation/results.json"
    return read(path) if path.exists() else []
