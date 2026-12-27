# FinRAG Final Release Readiness Report

**Date:** 2026-12-27  
**Git HEAD:** `d78fee2` (all changes left uncommitted; no push, no deploy)  
**Companion docs:** [FINRAG_PRODUCTION_READINESS_AUDIT.md](FINRAG_PRODUCTION_READINESS_AUDIT.md) · [FINRAG_DEPLOYMENT_GUIDE.md](FINRAG_DEPLOYMENT_GUIDE.md) · [FINRAG_PROJECT_PROFILE.md](FINRAG_PROJECT_PROFILE.md) · [FINRAG_PRODUCTION_REFRESH_REPORT.md](FINRAG_PRODUCTION_REFRESH_REPORT.md)

---

## 1. Executive Summary

- **Release Decision:** **`READY FOR CONTROLLED BETA`**
- **Rationale:** All **4 confirmed P1 deployment blockers** are fixed and verified (`+30 / -4` lines across 5 files), **zero P0 blockers** remain, and every local automated check passes (**108/108** pytest, **100/100** API regression, **3,450/3,450** PDFium numeric-token audit, **6/6** Playwright E2E, **7/7** local Phase-2 validation buckets, clean ESLint, and successful Vercel-style + local Next.js builds). Unrestricted public production release still requires: (1) an approved live Gemini evaluation on current code, (2) a staging deploy check of Vercel rewrite `Content-Length` / SSE behavior, (3) `pip-audit` / `npm audit` CVE scanning, and (4) awareness of single-worker in-memory sessions.

---

## 2. Final Architecture

- **Frontend (Vercel):** Next.js `16.5.3` / React `19` / Node `22`, proxying `/api/:path*` same-origin via server-only `FINRAG_API_URL` rewrite (`frontend/next.config.mjs`). No `NEXT_PUBLIC_*` secrets, no hardcoded `localhost` in client code.
- **Backend (Persistent Container — 1 worker):** Python `3.12`, FastAPI `v3.0`, Starlette `TrustedHostMiddleware` (`FINRAG_ALLOWED_HOSTS`), `access.Guard` (cookie auth, CSRF header `X-Finrag: 1`, rate limits, bounded request size, semaphore cap 6, unauthenticated `GET /health`), LangChain LCEL pipeline, BGE-small-en-v1.5 ONNX (`models/`, 55.87 MB), 35 FAISS `IndexFlatIP` indexes, optional BM25/RRF/MiniLM cross-encoder, deterministic `Decimal` ledger/ratio engine, optional Gemini (`gemini-3.1-flash-lite`) structured JSON quote selection.
- **Data Store (Read-only mounted volume):** `data/paints/` (~660 MB across 35 pinned PDFs, extracted text, facts, chunks, embeddings, indexes, `catalog.json`) + `data/accounts/` (SHA-256 account digests, outside HTTP roots).

---

## 3. Production Readiness Scorecard

| Area | Status | Evidence |
|---|---|---|
| Core financial correctness | **PASS** | `35/35` Phase-2 checks; `3,450/3,450` PDFium token audit (`0` issues); `Decimal` guards |
| Multi-company & reporting-basis isolation | **PASS** | `4/4` comparisons; `6/6` basis tests (no Indigo standalone/consolidated leakage) |
| Narrative retrieval (local) | **PASS** | `27/28` narrative evals (`14/14` FY26, `6/7` FY25, `7/7` FY24); `5/5` Phase-2 checks |
| Conversational context & abstention | **PASS** | `7/7` follow-up sequence; `8/8` abstentions; `22/22` holdout set-match |
| Citations & source PDF provenance | **PASS** | `28/28` PDFium citations verified; sandboxed `/api/reports/{key}/pdf` |
| Backend deployment config | **PASS** | `GET /health` (`200`), `FINRAG_ALLOWED_HOSTS`, dynamic `${PORT:-8000}`, `compose.yaml` valid |
| Frontend Vercel config | **PASS** | `FINRAG_API_URL` build & invalid-URL rejection verified; ESLint & `next build` clean |
| Security baseline (code-level) | **PASS (with caveats)** | Secrets gitignored; cookie flags; `401`/`403`/`413`/`422`/`429` verified; CVE scan pending |
| Live Gemini validation (latest code) | **NOT TESTED** | Key configured (`53` chars, `gemini-3.1-flash-lite`); awaiting explicit quota approval |
| Vercel edge proxy staging test | **NOT TESTED** | Must confirm `Content-Length` forwarding and SSE timeouts on first deploy |
| Multi-worker / horizontal scaling | **NOT SUPPORTED** | Single-process in-memory sessions & rate limits (`1` worker required) |

---

## 4. Critical & High-Priority Findings

- **P0 — Critical:** **None found.**
- **P1 — High (all 4 fixed and verified):**
  - **D1:** `frontend/next.config.mjs` lacked `FINRAG_API_URL` for Vercel rewrites (always fell back to `127.0.0.1:8000`).
  - **D2:** `finrag/api.py` `TrustedHostMiddleware` rejected hosted backend domains (`400 Invalid host header`).
  - **D3:** No unauthenticated HTTP `GET /health` probe (`401`) for container hosting platforms.
  - **D4:** `Dockerfile` hardcoded `--port 8000` instead of honoring cloud-injected `${PORT:-8000}`.

---

## 5. Fixes Implemented (`+30 / -4` lines, 5 files)

| File | Change | Verification |
|---|---|---|
| `frontend/next.config.mjs` | Added validated server-only `FINRAG_API_URL` env var (strips trailing slash, rejects invalid non-`http(s)://` origins), preserving local/test/container fallbacks | Tested valid/invalid origins via Node + full `next build` with `FINRAG_API_URL` set |
| `finrag/api.py` | Added optional comma-separated `FINRAG_ALLOWED_HOSTS` (ignores `*`); added minimal `GET /health` returning `{"status": "ok"}` | `tests/test_deployment.py` (`200` on allowed host, `400` on rogue host) |
| `finrag/access.py` | Allowed `GET /health` through `access.Guard` without session auth while preserving security headers (`nosniff`, `no-store`, `x-request-id`) | `tests/test_deployment.py` (`GET /health` → `200`, `POST /health` → `403`, `/api/reports` → `401`) |
| `Dockerfile` | Changed `CMD` to `sh -c "exec python -m uvicorn finrag.api:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --no-proxy-headers"` | Verified shell command syntax & unchanged single-worker behavior |
| `compose.yaml` | Updated container healthcheck from raw TCP socket to `http://127.0.0.1:8000/health` | `yaml.safe_load` syntax check passed |
| `tests/test_deployment.py` | Added 2 regression tests for `/health` auth bypass boundaries and `FINRAG_ALLOWED_HOSTS` | Included in `pytest -q` (`108 passed`) |

---

## 6. Tests Executed & Results

| Suite | Result | Notes |
|---|---|---|
| `pytest -q` | **108 passed (35.80 s)** | Includes new `tests/test_deployment.py` (+2) & `tests/test_gap_closure.py` (+33) |
| API 100-case regression (post-fix) | **80/80 dev, 20/20 heldout (0 missed)** | `52.5 ms` dev mean during concurrent build (`19.50 ms` idle post-refresh) |
| `evaluation/production_readiness_results.json` | **Calc 35/35 · Multi 4/4 · Basis 6/6 · Narr 5/5 · Conv 7/7 · Abstain 8/8 · Citations 28/28** | Strictly separated category scores (no blended score) |
| PDFium numeric-token audit (all 35 reports) | **3,450 / 3,450 (0 issues)** | Verified post-refresh in previous phase; zero data edits since |
| Narrative evals (local) | **27/28** | FY26 `14/14`, FY25 blind `6/7`, FY24 final `7/7` |
| Frontend ESLint (`npm run lint`) | **PASS (0 errors)** | Unchanged UI |
| Next.js production build (`FINRAG_API_URL` set) | **PASS** | Compiled in 8.9 s; TypeScript clean |
| Next.js production build (clean local) | **PASS** | Compiled in 4.6 s; TypeScript clean |
| `FINRAG_API_URL` validation smoke check | **PASS** | Trailing slash stripped; invalid origin rejected |
| Playwright E2E (`python -m scripts.browser_test`) | **6 passed (19.6 s)** | Authenticated full flow, citations, responsive `390px`/`1280px`, empty state |
| `compose.yaml` YAML + `py_compile` | **PASS** | Clean syntax |
| Live local server check | **PASS** | `3000/` → `200`, `8000/api/reports` → `401` (pre-existing server process on `8000` still runs older code until restarted, so `/health` returned `401` on that old PID) |
| Live Gemini evaluation | **SKIPPED (approval required)** | No quota consumed |
| `pip-audit` / `npm audit` | **SKIPPED (offline)** | Run in connected CI before public launch |
| Manual Vercel/Docker cloud deploy | **SKIPPED (prohibited)** | Explicit no-deploy instruction respected |

---

## 7. Live Gemini Validation Status

- Credentials verified present without exposing values: `GEMINI_API_KEY` set (`53` chars), `GEMINI_MODEL=gemini-3.1-flash-lite` (valid regex).
- **Not executed yet** to respect quota approval rules. Estimated focused validation: **10–14 requests**, ~12k–28k input tokens, ~1k–2k output tokens (Flash-Lite tier). Run after approval to score `model_answer_quality` and live quote selection across all 7 issuers.

---

## 8. Financial-Data & Citation Verification

- **All 7 companies validated locally** via `evaluation/production_readiness_results.json` (`35/35` calculations, `28/28` PDFium citations verified verbatim on cited pages with matching company, year, reporting basis, unit, and value).
- **Production refresh state intact:** `shalimar-2024..2026` EBITDA (`-46.05`/`-45.97`, `-46.84`/`-46.81`, `-20.48`/`-18.55`), `asian-2023` D/E (`0.0591 x`), `nerolac-2026` consolidated payables (`₹1,164.66 cr`), and control `akzo-2026` (`100/100` rows unchanged).

---

## 9. Security Audit Summary

- **Passed:** `.env`, `models/`, `data/*`, `backup/` gitignored and untracked; `.dockerignore` excludes secrets/data; zero `NEXT_PUBLIC_` secrets or hardcoded backend URLs; `HttpOnly`/`SameSite=Strict`/`FINRAG_SECURE_COOKIE=1` cookie; `X-Finrag: 1` CSRF marker; SHA-256 account filenames; rate limits & `16 KB` body limit; sandboxed PDF headers; scrubbed validation errors & non-sensitive logs; prompt-injection defense + verbatim substring verification; wildcard `*` rejected in `FINRAG_ALLOWED_HOSTS`.
- **Unverified / deferred:** `pip-audit`/`npm audit` CVE scans, hosting-platform TLS/WAF/DDoS settings, secret rotation, and live reverse-proxy `Content-Length` handling.

---

## 10. Vercel & Backend Hosting Readiness

- **Frontend (Vercel):** **Ready** — Root Directory `frontend`, Node `22`, `npm ci`, `npm run build`, server-only `FINRAG_API_URL = https://<backend-host>`. Full steps in [FINRAG_DEPLOYMENT_GUIDE.md](FINRAG_DEPLOYMENT_GUIDE.md).
- **Backend (Persistent Container):** **Ready** — Docker target `api`, **1 worker**, `GET /health`, `FINRAG_ALLOWED_HOSTS`, `FINRAG_SECURE_COOKIE=1`, `${PORT:-8000}`, **1 GB RAM min** (2 GB recommended with `neural` reranking; measured **303.6 MB** RSS with all 35 stores cached), read-only volumes for `data/paints` (~660 MB), `models` (~56 MB), and `data/accounts` (< 1 MB) readable by UID `10001`.

---

## 11. Environment-Variable Checklist

- Frontend: `FINRAG_API_URL` (required, server-only, origin URL without path/trailing slash).
- Backend: `FINRAG_ALLOWED_HOSTS` (required, exact hostnames), `FINRAG_SECURE_COOKIE=1` (required for HTTPS), `PORT` (platform-injected, default `8000`), `GEMINI_API_KEY` (optional, secret), `GEMINI_MODEL` (optional), `FINRAG_RANKING` (optional, default `baseline`).

---

## 12. Remaining Known Limitations

1. `nerolac-2026` standalone `micro dues` (p. 272 wrapped line) — abstains safely (P2).
2. `shalimar-2022` consolidated `equity` (p. 141 split with no subtotal line) — abstains safely (P2).
3. `indigo-2025` p. 7 narrative miss (outlook inside CSR-dominated chunk) — returns verified cited excerpts on other pages (P2).
4. 8 deferred filings with wrapped `other dues` (`asian-2024..2025`, `nerolac-2022..2025`, `sirca-2025..2026`, +26 rows total) — safely marked unavailable (P2).
5. Single-process in-memory sessions & rate limits (`1` worker only; sessions reset on restart) (P2).
6. Live `Content-Length` / SSE timeout check through Vercel edge proxy pending first staging deploy (P2).
7. Minor `"local server"` / `"this device"` copy in `frontend/app/page.tsx` (P3).
8. Existing local server on PID `18428` (`127.0.0.1:8000`) should be restarted so it serves the updated `/health` endpoint locally.

---

## 13. Rollback & Recovery Considerations

- **Production data backup:** `D:\Projects\Fintech\backup\refresh-20261227-095625` (36 files SHA-256-verified + 210 protected fingerprints). Rollback steps documented in [FINRAG_PRODUCTION_REFRESH_REPORT.md](FINRAG_PRODUCTION_REFRESH_REPORT.md).
- **Code rollback:** Revert the 5 modified files (`Dockerfile`, `compose.yaml`, `finrag/access.py`, `finrag/api.py`, `frontend/next.config.mjs`) and remove `tests/test_deployment.py` if needed.
- **Cloud rollback:** Vercel instant deployment rollback to previous build; container host revert to previous image tag.

---

## 14. Final Release Recommendation

**`READY FOR CONTROLLED BETA`** — Deploy the FastAPI container (`1` worker, read-only volumes, `FINRAG_ALLOWED_HOSTS`, `FINRAG_SECURE_COOKIE=1`) and Vercel frontend (`FINRAG_API_URL`) to a private/staging beta first, execute the 9-step post-deployment smoke test in [FINRAG_DEPLOYMENT_GUIDE.md](FINRAG_DEPLOYMENT_GUIDE.md) (confirming `Content-Length` forwarding and SSE streaming through Vercel), run `pip-audit`/`npm audit` in CI, and run the optional 10–14-call live Gemini validation once approved before opening broadly.
