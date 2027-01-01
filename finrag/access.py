"""Single-process session, quota and admission controls. Keep account files outside HTTP roots."""
from collections import Counter, defaultdict, deque
from contextvars import ContextVar
from hashlib import sha256
from pathlib import Path
from threading import Lock, BoundedSemaphore
from time import monotonic
import ipaddress
import json
import logging
import os
import re
import secrets
import sys

from fastapi import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse

DIGEST = re.compile("[0-9a-f]{64}")
ACCOUNTS = Path(__file__).resolve().parents[1] / "data" / "accounts"
owner = ContextVar("owner", default=None)
sessions = {}
windows = defaultdict(deque)
counts = Counter()
mutex = Lock()
capacity = BoundedSemaphore(6)
guests = BoundedSemaphore(4)  # Visitors of the web page never take all answer slots from API users.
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


def hosted_accounts():
    """Accounts for hosts without file mounts, as <username digest>:<key digest> pairs."""
    pairs = (p.strip().split(":") for p in os.getenv("FINRAG_ACCOUNTS", "").split(","))
    return {p[0]: p[1] for p in pairs if len(p) == 2 and all(map(DIGEST.fullmatch, p))}


def account(name):
    handle = digest(name)
    try:
        return json.loads((ACCOUNTS / (handle + ".json")).read_bytes())["key"]
    except (OSError, ValueError, TypeError, KeyError):
        return hosted_accounts().get(handle)


def key_owner(token):
    """The account handle that a login key belongs to, for programs that send the key itself."""
    found = None
    want = digest(token)
    keys = hosted_accounts()
    for path in ACCOUNTS.glob("*.json"):
        try:
            keys[path.stem] = json.loads(path.read_bytes())["key"]
        except (OSError, ValueError, TypeError, KeyError):
            continue
    for handle, key in keys.items():
        if secrets.compare_digest(key, want):
            found = handle
    return found


def sent_key(request):
    """The key of a non-browser client. X-API-Key comes first: a private Space uses Authorization itself."""
    if key := request.headers.get("x-api-key"):
        return key
    scheme, _, value = request.headers.get("authorization", "").partition(" ")
    return value.strip() if scheme.lower() == "bearer" and not value.strip().startswith("hf_") else ""


def export():
    """The FINRAG_ACCOUNTS value for the local accounts. Digests only, never a login key."""
    return ",".join(f"{p.stem}:{json.loads(p.read_bytes())['key']}" for p in sorted(ACCOUNTS.glob("*.json")))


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


def visitor(request):
    """Who a web page visitor is for the limits: a digest of the public address, never stored or logged.

    The hosting proxy appends the address it saw, so the last public one counts. Entries before it
    come from the client and could be invented.
    """
    hops = request.headers.get("x-forwarded-for", "").split(",")
    for hop in reversed([*([request.client.host] if request.client else []), *hops]):
        try:
            if ipaddress.ip_address(hop.strip()).is_global:
                return "guest:" + digest(hop.strip())
        except ValueError:
            continue
    return "guest:local"


def admit_guest(identity):
    """Limits for visitors without a key: 20 questions a minute each and 120 together."""
    with mutex:
        if len(windows) > 2000:  # Forget visitors who have been away for a minute.
            old = monotonic() - 60
            for k in [k for k, w in windows.items() if k[0].startswith("guest:") and (not w or w[-1] <= old)]:
                del windows[k]
    consume(identity, "Question", 20)
    consume("global", "Web page", 120)


def set_session(response, value, age):
    """Set the session cookie, or clear it with an empty value and zero age.

    Hugging Face shows a Space inside its own site, where browsers drop strict cookies.
    There the cookie is partitioned: it only works under the site it was set in. Requests
    that change anything also need the X-Finrag header, which other sites cannot send.
    """
    embedded = bool(os.getenv("SPACE_HOST"))
    response.set_cookie(COOKIE, value, max_age=age, httponly=True, path="/api",
                        samesite="none" if embedded else "strict",
                        secure=embedded or os.getenv("FINRAG_SECURE_COOKIE") == "1")
    if embedded:
        response.headers["set-cookie"] += "; Partitioned"


def login(name, token, response):
    key = account(name)
    if not key or not secrets.compare_digest(key, digest(token)):
        # Only failures are throttled, so an attacker cannot lock out a valid user.
        consume("global", "Sign-in", 20)
        raise HTTPException(401, "Invalid account or access key.")
    session = secrets.token_urlsafe(32)
    now = monotonic()
    with mutex:
        for k, (_, _, expires) in list(sessions.items()):
            if expires <= now:
                del sessions[k]
        sessions[digest(session)] = name, key, now + TTL
    set_session(response, session, TTL)
    return {"authenticated": True}


def principal(request):
    if key := sent_key(request):
        if len(key) <= 128 and (handle := key_owner(key)):
            return handle
        consume("global", "API key", 60)  # Only failures count, so valid clients are never locked out.
        raise HTTPException(401, "Invalid API key.")
    with mutex:
        info = sessions.get(digest(request.cookies.get(COOKIE, "")))
    if info and info[2] > monotonic() and account(info[0]) == info[1]:
        return digest(info[0])
    raise HTTPException(401, "Sign in to access FinRAG.")


class Guard:
    def __init__(self, app, public=None, official=None, open_to_guests=()):
        self.app = app
        self.open_to_guests = open_to_guests  # POST paths of the web page. They need no account, but have limits.
        self.official = official or {}  # PDF path to the issuer's own public link.
        self.public = public or {}  # Path to extra response headers. Everything else needs an account.

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        req = Request(scope)
        path = scope["path"]
        known = ("/api/session", "/api/reports", "/api/ask", "/api/query", "/api/benchmark", *self.public, *self.open_to_guests)
        endpoint = path if path in known else "other"
        rid = secrets.token_hex(8)
        start = monotonic()
        status = 500
        slot = None
        page = req.method in ("GET", "HEAD") and path in self.public
        context = None

        async def respond(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                if page:
                    message["headers"].extend(self.public[path])
                message["headers"].extend([(b"x-request-id", rid.encode()), (b"cache-control", b"private, no-store"),
                                           (b"x-content-type-options", b"nosniff")])
                if os.getenv("FINRAG_SECURE_COOKIE") == "1":
                    message["headers"].append((b"strict-transport-security", b"max-age=31536000"))
            await send(message)
        try:
            if page:
                await self.app(scope, receive, respond)
                return
            # Browsers send cookies by themselves, so a change also needs a header that other sites
            # cannot send. An API key is such a header already.
            if req.method not in ("GET", "HEAD") and req.headers.get("x-finrag") != "1" and not sent_key(req):
                raise HTTPException(403, "Missing request marker.")
            if req.method == "POST":
                length = req.headers.get("content-length", "")
                if not length.isdigit() or len(length) > 12:
                    raise HTTPException(411, "A bounded request body is required.")
                if int(length) > 16384:
                    raise HTTPException(413, "Request too large.")
            if req.method == "POST" and path in self.open_to_guests:
                identity = visitor(req)
                context = owner.set(identity)
                admit_guest(identity)
                if not guests.acquire(False):
                    raise HTTPException(503, "All answer slots are busy. Retry shortly.")
                slot = guests
            elif not (path == "/api/session" and req.method == "POST"):
                try:
                    identity = principal(req)
                except HTTPException:
                    # A link opened from the Hugging Face page starts a tab without the session.
                    if req.method != "GET" or path not in self.official or not os.getenv("SPACE_HOST"):
                        raise
                    await RedirectResponse(self.official[path], 302)(scope, receive, respond)
                    return
                context = owner.set(identity)
                consume(identity, "Request", 180)
                if path in ("/api/ask", "/api/query"):
                    if not capacity.acquire(False):
                        raise HTTPException(503, "All answer slots are busy. Retry shortly.")
                    slot = capacity
            await self.app(scope, receive, respond)
        except HTTPException as error:
            await JSONResponse({"detail": error.detail}, status_code=error.status_code,
                               headers=error.headers)(scope, receive, respond)
        finally:
            if slot:
                slot.release()
            if context is not None:
                owner.reset(context)
            with mutex:
                counts[f"http_{status}"] += 1
            log.info("finrag request=%s route=%s status=%d duration_ms=%.1f", rid, endpoint, status,
                     (monotonic()-start)*1000)


if __name__ == "__main__":
    if sys.argv[1:] == ["--export"]:
        print(export())
        raise SystemExit
    if len(sys.argv) != 2 or not sys.stdout.isatty():
        raise SystemExit("Run python -m finrag.access USERNAME in a private interactive terminal.")
    print("Save this login key now. It will not be shown again.")
    print(issue(sys.argv[1]))
