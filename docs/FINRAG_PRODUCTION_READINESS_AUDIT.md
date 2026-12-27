# FinRAG Production Readiness Audit

**Date:** 2026-12-27  
**Git HEAD:** `d78fee2` (working tree also holds uncommitted `docs/FINRAG_PRODUCTION_REFRESH_AUDIT.md`, `docs/FINRAG_PRODUCTION_REFRESH_REPORT.md`, and `evaluation/production_readiness_results.json`)  
**Target release topology:** Next.js frontend on **Vercel** + persistent containerized FastAPI backend (NOT serverless).

---

## 1. Architecture Verified from Source

- **Backend:** FastAPI (`finrag/api.py`, v3.0) behind `access.Guard` and `TrustedHostMiddleware`; LCEL pipeline in `finrag/research.py`; deterministic Decimal ledger/ratios in `finrag/ledger.py` & `finrag/ratios.py`; BGE-small-en-v1.5 ONNX (`models/`, 55.87 MB total including MiniLM reranker); FAISS `IndexFlatIP` (35 indexes, 35.32 MB); optional BM25/RRF/cross-encoder (`finrag/ranking.py`); Gemini JSON-only transport (`finrag/provider.py` via `langchain-google-genai`).
- **Frontend:** Next.js `^16` (16.5.3 installed), React `^19`, Node `22`, Tailwind CSS v4. All browser API calls use relative `/api/...` paths rewritten server-side by `frontend/next.config.mjs` (zero hardcoded `localhost` or `NEXT_PUBLIC_` secrets in client code).
- **Corpus & Assets (all gitignored under `data/paints/`):** 7 issuers, 35 annual reports (FY2022–FY2026), 9,077 pages, 24,112 chunks: `source/` 521.71 MB (70 files), `text/` 32.43 MB, `chunks/` 33.85 MB, `embeddings/` 35.32 MB, `indexes/` 35.32 MB, `facts/` 1.81 MB, `catalog.json` 38.7 KB (~660 MB total).
- **Auth & state:** Single-process in-memory session dictionary (`access.sessions`), per-user/global in-memory sliding-window rate limits (`access.windows`), concurrency semaphore (`BoundedSemaphore(6)`), hashed account key files in `data/accounts/` (outside HTTP roots).

---

## 2. Category Evaluation

### A. Backend Reliability
- Startup/shutdown clean; single-process Uvicorn (`--no-access-log --no-proxy-headers`).
- **Confirmed P1 blocker:** No unauthenticated HTTP health endpoint. `GET /health` currently returns `401 Unauthorized` (live-checked on `127.0.0.1:8000`). Container hosts (Render, Railway, Fly.io, Cloud Run) fail health checks without it.
- **Confirmed P1 blocker:** `TrustedHostMiddleware` in `finrag/api.py:23-27` hardcodes `["localhost", "127.0.0.1", "testserver"]` (+ `["api"]` if `FINRAG_CONTAINER=1`). Any hosted backend domain returns `400 Invalid host header`.
- **Confirmed P1 blocker:** `Dockerfile:11` hardcodes `--port 8000` instead of honoring `${PORT:-8000}`.
- Exception handling: `RequestValidationError` scrubbed (`422`), `ProviderError` mapped cleanly (`429`/`400`/`401`/`403`/`404`/`5xx`), `Exception` logs only `type(exc).__name__`, retrieval failures log only `type(exc).__name__` (no secrets, questions, or report keys).
- Gemini client: `request_timeout=25`, `retries=1`, `Connection: close`, strict JSON schema with ID enum.
- Concurrency/state: In-memory `sessions`, `windows`, and `BoundedSemaphore(6)` require **exactly 1 worker process** (sessions reset on container restart).
- Caching: `mtime_ns`-keyed LRU caches for `catalog.json`, `facts/`, `chunks/`, `store()`, `sparse()`, `_page_lookup()`, `vector(16)`, `_chunk_meta(35)`.

### B. RAG Reliability
- Local end-to-end validation saved in `evaluation/production_readiness_results.json` (no live Gemini calls consumed):
  - `financial_calculations`: **35/35**
  - `multi_company_comparisons`: **4/4**
  - `reporting_basis`: **6/6**
  - `narrative_retrieval`: **5/5**
  - `conversation_context`: **7/7**
  - `unsupported_abstentions`: **8/8**
  - `pdfium_citations`: **28/28**
  - `model_answer_quality`: **Not tested** (live Gemini evaluation requires explicit approval before quota use).
- Retrieval failure safety: `retrieve()` logs and yields `[]` (abstains cleanly instead of fabricating).

### C. Financial Correctness
- Deterministic `Decimal` arithmetic (`finrag/ratios.py`), unit/currency validation (`INR`), duplicate-conflict guard, non-positive equity/prior-revenue guards, `amount()` returning `None` for blank/`Nil`/`N/A` (never zero).
- Post-refresh PDFium audit verified **3,450 / 3,450** numeric tokens with **0 issues**.
- Consolidated and standalone remain strictly separated (verified including Indigo FY2022–23 standalone-only and Indigo FY2026 mixed query).
- Known limitation: Shalimar FY2026 consolidated EBITDA includes 4.60 cr exceptional item (`-20.48` vs p. 36 `-15.87` before exceptional items), matching the documented formula and UI note.

### D. Frontend Reliability
- Live homepage check on `127.0.0.1:3000/`: **`200 OK`**.
- **Confirmed P1 blocker:** `frontend/next.config.mjs:6` hardcodes rewrite destination to `http://127.0.0.1:8000/api/:path*` (or `http://api:8000/api/:path*` when `FINRAG_CONTAINER=1`). There is no `FINRAG_API_URL` environment variable for Vercel production deployments.
- Error, loading, empty, timeout (`45s` abort), cancel, retry, and `401` sign-in states are implemented and covered by Playwright (`6` tests in `frontend/e2e/`).
- Minor P3 wording: `page.tsx:150` and `:264` say `"local server"` / `"this device"` (left unchanged to avoid altering UI copy unnecessarily).

### E. Security Audit
**Actually checked:**
- `.env` NOT tracked in Git (`git ls-files .env data/ models/ backup/` returned only `data/.gitkeep`).
- `.gitignore` excludes `.env`, `.env.local`, `models/`, `data/*`, `backup/`, `*.pdf`, `*.log`, `.next/`.
- `.dockerignore` excludes `**/.env*`, `data/`, `models/`, `__pycache__/`, `node_modules/`.
- Zero hardcoded URLs or `NEXT_PUBLIC_` secrets in `frontend/app/` and `frontend/components/`.
- Auth cookie: `HttpOnly`, `SameSite=Strict`, `Secure` gated by `FINRAG_SECURE_COOKIE=1` (must be `1` in HTTPS production!), 8h TTL, SHA-256 account filenames (`^[a-z][a-z0-9_-]{1,39}$`, immune to path traversal), `secrets.compare_digest`.
- CSRF/request marker: `POST` requires `X-Finrag: 1`.
- Rate limiting: 20 sign-ins/min global, 180 req/min/user, 10 cloud/min/user, 100 cloud/day/user, body cap `16,384` bytes (`413`), concurrency cap `6`.
- PDF serving: allowlisted against `URLS`, SHA-256 verified against `PIN`, served with `Content-Security-Policy: sandbox; default-src 'none'` and `X-Content-Type-Options: nosniff`.
- Prompt injection: prompts treat document text as untrusted; Gemini returns JSON `{id: enum, quote: str}`; `generate()` checks verbatim containment in candidate text and `verify()` checks verbatim containment in pinned extracted page text.
- Logging: `finrag_trace` excludes credentials, account names, questions, excerpts, vectors, and answers; error logs emit exception class name only.
- Validation errors: `RequestValidationError` returns generic message without echoing submitted fields/keys.
- **Unverified / limitations:** Dependency CVE scanning (`pip-audit` / `npm audit`) not run offline; TLS termination, DDoS/WAF, multi-instance distributed rate limiting, and secret rotation must be configured at the hosting platform; `access.Guard` returns `411 Length Required` if a reverse proxy strips `Content-Length` on `POST` (must verify on first staging deploy through Vercel rewrites).

### F. Live Gemini Configuration Check (No Secrets Printed)
- `GEMINI_API_KEY`: **Configured** (53 chars, value NOT printed).
- `GEMINI_MODEL`: **`gemini-3.1-flash-lite`** (valid regex match).
- **Approval requested before live run:** A focused live validation (e.g., 10–14 representative narrative/mixed quote-selection queries across the 7 issuers) is estimated at **10–14 requests**, ~12k–28k input tokens and ~1k–2k output tokens (within typical Flash-Lite quota, minimal cost). Per instructions, **no live Gemini requests were executed yet**.

---

## 3. Known Data Limitations Re-Verification (Phase 3)

| Item | Present in Source PDF? | Responsible Layer | Blocks Core User Journey? | Safe Handling Verified? |
|---|---|---|---|---|
| `nerolac-2026` standalone `micro dues` (p. 272) | Yes (wrapped two-line row) | `ledger.py` extraction | No (P2) | Yes — abstains instead of reporting 0 |
| `shalimar-2022` consolidated `equity` (p. 141) | Split across `Equity Share Capital` (1,444.35) & `Other Equity` (35,748.34); no `Total Equity` subtotal line | `ledger.py` extraction | No (P2) | Yes — abstains (`production_readiness_results.json` confirms) |
| `indigo-2025` p. 7 narrative miss | Yes (at bottom of CSR-dominated chunk) | `paint_index.py` chunking/ranking | No (P2) | Yes — returns verified cited excerpts (`p. 54`, `p. 118`), no fabrication |
| 8 deferred filings wrapped `other dues` (`asian-2024..2025`, `nerolac-2022..2025`, `sirca-2025..2026`, +26 rows total) | Yes | Deferred from targeted refresh by design | No (P2) | Yes — marks `payables` unavailable rather than 0 |

---

## 4. Classified Findings & Minimal Proposed Fixes

| Severity | ID | Finding | Affected File | Minimal Fix Proposed |
|---|---|---|---|---|
| **P1** | D1 | Hardcoded `127.0.0.1:8000` / `api:8000` rewrite destination breaks Vercel frontend → backend connectivity | `frontend/next.config.mjs` | Support server-only `FINRAG_API_URL` env var (validating `http://` or `https://`, stripping trailing slash), keeping existing local/test/container fallbacks |
| **P1** | D2 | `TrustedHostMiddleware` rejects hosted backend domains (`400 Invalid host header`) | `finrag/api.py` | Read optional comma-separated `FINRAG_ALLOWED_HOSTS` env var; keep loopback default when unset |
| **P1** | D3 | No unauthenticated HTTP `GET /health` probe (`401`) for container hosting platforms | `finrag/access.py`, `finrag/api.py`, `compose.yaml` | Add minimal `GET /health` returning `{"status": "ok"}`, allow through `access.Guard` on GET only, update `compose.yaml` healthcheck |
| **P1** | D4 | `Dockerfile` hardcodes `--port 8000`, ignoring cloud-injected `$PORT` | `Dockerfile` | Use `sh -c "exec python -m uvicorn finrag.api:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --no-proxy-headers"` |
| **P2** | O1 | `access.Guard` rejects chunked `POST` without `Content-Length` (`411`) | `finrag/access.py` | Document and verify against Vercel rewrite proxy on staging deploy (do not weaken DoS body limit blindly) |
| **P2** | O2 | In-memory sessions/rate limits require 1 worker & reset on restart | `finrag/access.py` | Document single-worker constraint; future multi-worker release requires external session store |
| **P2** | O3 | 4 known data limitations above | `data/paints/`, `finrag/ledger.py` | Deferred (non-blocking, safely handled) |
| **P2** | O4 | Dependency CVE scan (`pip-audit` / `npm audit`) not executed offline | Dependencies | Run in CI or connected operator environment prior to public launch |
| **P3** | U1 | Minor `"local server"` / `"this device"` copy in `frontend/app/page.tsx` | `frontend/app/page.tsx` | Deferred to keep UI unchanged |
