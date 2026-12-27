"""Single-process session, quota and admission controls. Keep account files outside HTTP roots."""
from collections import Counter, defaultdict, deque
from contextvars import ContextVar
from hashlib import sha256
from pathlib import Path
from threading import Lock, BoundedSemaphore
from time import monotonic
import json
import logging
import os
import re
import secrets
import sys

from fastapi import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse

ACCOUNTS = Path(__file__).resolve().parents[1] / "data" / "accounts"
owner = ContextVar("owner", default=None)
sessions = {}
windows = defaultdict(deque)
counts = Counter()
mutex = Lock()
capacity = BoundedSemaphore(6)
log = logging.getLogger("uvicorn.error")
COOKIE = "finrag_session"
TTL = 8 * 3600


def digest(value):
    return sha256(value.encode()).hexdigest()


def issue(name):
    if not re.fullmatch("[a-z][a-z0-9_-]{1,39}", name):
        raise ValueError("Use 2–40 lowercase letters, digits, underscores or hyphens.")
    ACCOUNTS.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    handle = ACCOUNTS / (digest(name) + ".json")
    with handle.open("x", encoding="utf8") as f:
        json.dump(dict(key=digest(token)), f)
    return token


def account(name):
    try:
        return json.loads((ACCOUNTS / (digest(name) + ".json")).read_bytes())["key"]
    except (OSError, ValueError, TypeError, KeyError):
        return None


def consume(identity, bucket, limit, seconds=60):
    now = monotonic()
    with mutex:
        window = windows[identity, bucket]
        while window and window[0] <= now - seconds:
            window.popleft()
        if len(window) >= limit:
            counts["limited"] += 1
            raise HTTPException(429, f"{bucket} limit reached. Retry later.", headers={
                "Retry-After": str(max(1, int(window[0]+seconds-now)+1))})
        window.append(now)


def login(name, token, response):
    key = account(name)
    if not key or not secrets.compare_digest(key, digest(token)):
        raise HTTPException(401, "Invalid account or access key.")
    session = secrets.token_urlsafe(32)
    now = monotonic()
    with mutex:
        for k, (_, _, expires) in list(sessions.items()):
            if expires <= now:
                del sessions[k]
        sessions[digest(session)] = name, key, now + TTL
    response.set_cookie(COOKIE, session, max_age=TTL, httponly=True, samesite="strict",
                        secure=os.getenv("FINRAG_SECURE_COOKIE") == "1", path="/api")
    return {"authenticated": True}


def principal(request):
    with mutex:
        info = sessions.get(digest(request.cookies.get(COOKIE, "")))
    if info and info[2] > monotonic() and account(info[0]) == info[1]:
        return info[0]
    raise HTTPException(401, "Sign in to access FinRAG.")


class Guard:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        req = Request(scope)
        path = scope["path"]
        endpoint = path if path in ("/api/session", "/api/reports", "/api/ask", "/api/benchmark") else "other"
        rid = secrets.token_hex(8)
        start = monotonic()
        status = 500
        slot = False
        context = None

        async def respond(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message["headers"].extend([(b"x-request-id", rid.encode()), (b"cache-control", b"private, no-store"),
                                           (b"x-content-type-options", b"nosniff")])
            await send(message)
        try:
            if path == "/health" and req.method == "GET":
                await self.app(scope, receive, respond)
                return
            if req.method == "POST":
                if req.headers.get("x-finrag") != "1":
                    raise HTTPException(403, "Missing request marker.")
                limit = 26 * 1024**2 if path == "/api/reports" else 16384
                length = req.headers.get("content-length", "")
                if not length.isdigit() or len(length) > 12:
                    raise HTTPException(411, "A bounded request body is required.")
                if int(length) > limit:
                    raise HTTPException(413, "Request too large.")
            if path == "/api/session" and req.method == "POST":
                consume("global", "Sign-in", 20)
            else:
                identity = principal(req)
                context = owner.set(identity)
                consume(identity, "Request", 180)
                if path == "/api/reports" and req.method == "POST":
                    consume(identity, "Upload", 5)
                if path == "/api/ask":
                    slot = capacity.acquire(False)
                    if not slot:
                        raise HTTPException(503, "All answer slots are busy. Retry shortly.")
            await self.app(scope, receive, respond)
        except HTTPException as error:
            await JSONResponse({"detail": error.detail}, status_code=error.status_code,
                               headers=error.headers)(scope, receive, respond)
        finally:
            if slot:
                capacity.release()
            if context is not None:
                owner.reset(context)
            with mutex:
                counts[f"http_{status}"] += 1
            log.info("finrag request=%s route=%s status=%d duration_ms=%.1f", rid, endpoint, status,
                     (monotonic()-start)*1000)


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.stdout.isatty():
        raise SystemExit("Run python -m finrag.access USERNAME in a private interactive terminal.")
    print("Save this login key now. It will not be shown again.")
    print(issue(sys.argv[1]))
