# FinRAG — Project Profile & Resume Summary

> Every metric and claim below is backed by verified local repository files, test runs, or independent PDFium audits as of **2026-12-27**. No unverified production-scale, user-count, or enterprise claims are included.

---

## 1. Project Overview

- **Problem solved:** Annual reports for Indian listed companies span 150–460+ PDF pages mixing consolidated and standalone tables, wrapped line items, restated comparatives, and narrative commentary. Generic chatbots hallucinate numbers, confuse reporting bases, or skip citations.
- **Target users:** Equity research students, junior financial analysts, and developers evaluating auditable domain-specific RAG pipelines.
- **Industry focus:** Indian Paints & Coatings (7 listed issuers: Asian Paints, Berger Paints, Kansai Nerolac, Indigo Paints, Akzo Nobel India / JSW Dulux, Shalimar Paints, and Sirca Paints).
- **Core capabilities:** Reported fact lookup, deterministic ratio & margin calculations, multi-year and cross-company comparisons (including mixed issuer-year queries), consolidated vs. standalone isolation, hybrid narrative retrieval with verbatim page citations, bounded conversational follow-ups, and optional Gemini quote selection.

---

## 2. Technical Architecture

- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS v4, Playwright E2E tests (6 authenticated & responsive journeys). Same-origin `/api/*` rewrite proxy configured via `FINRAG_API_URL`.
- **Backend:** Python 3.12, FastAPI, Starlette (`TrustedHostMiddleware`), SSE streaming (`POST /api/ask`), single-process authenticated session/rate-limit middleware (`HttpOnly`, `SameSite=Strict`, `Secure` cookie option, `X-Finrag` CSRF marker, hashed account storage).
- **LLM & Orchestration:** LangChain / LCEL pipeline (`plan → strategy → retrieve → validate → compute → generate → verify → format_response`) with optional Gemini (`gemini-3.1-flash-lite`) structured JSON quote selection (`id` enum + verbatim substring verification).
- **Retrieval & Reranking:** BGE-small-en-v1.5 ONNX embeddings (384-dim), per-filing exact inner-product search (NumPy), optional BM25 + Reciprocal Rank Fusion (`k=60`) and quantized MiniLM ONNX cross-encoder reranking.
- **Financial Calculation Engine:** Deterministic `Decimal` arithmetic (`finrag/ratios.py`) over pinned `data/paints/facts/*.json` ledgers, handling currency/unit conversion (INR crore/lakh/million/thousand), negative/parenthesized figures, non-positive equity/base guards, and conflicting-duplicate rejection.
- **Data Ingestion & Integrity:** Pinned official annual report PDFs verified by SHA-256 (`PyMuPDF` layout extraction + independent `pypdfium2` numeric-token audit); atomic `*.tmp` → `.replace()` writes; offline `scripts/refresh.py` integrity checker.
- **Evaluation & Testing:** `pytest` backend suite, 100-case authenticated FastAPI SSE regression suite (`development` n=80, `heldout` n=20), 28-case narrative evaluation suite, 22-case gap-closure holdout set, 10-case unseen paraphrase check, Playwright browser suite, ESLint, and Next.js production build.

---

## 3. Verified Engineering Contributions

- Built and hardened a **dual-path LCEL financial research pipeline** separating deterministic structured-ledger computation from hybrid narrative retrieval, preventing LLM arithmetic hallucination.
- Closed **query-understanding and issuer-year pairing defects**: implemented longest-branch regex metric matching (`_literal_len`), Indian fiscal-year span parsing (`FY2024-25` → FY2025), positional company-year pairing (eliminating Cartesian products), and conservative inflection-safe spelling repair.
- Enforced **reporting-basis integrity** (`basis_compatible`) across structured rows, prose chunks, dangling next-table headings, and split-chunk headers, blocking consolidated prose/table leakage into standalone Indigo FY2026 answers.
- Added **metric-direction-aware interpretation** (`METRIC_DIRECTION` / `METRIC_CONTEXT`) distinguishing numerical rankings (`highest`/`lowest`) from qualitative judgement (`better`) on context-dependent metrics such as debt-to-equity, current ratio, and operating expenses.
- Improved **extraction reliability** in `finrag/ledger.py` for wrapped `other dues`, comma-delimited `depreciation, amortisation and impairment`, margin-prefixed `borrowings`, and missing-value tokens (`Nil`, `N/A`, `-`, `(0)`), then executed a **backup-verified, targeted production refresh** of 5 filings with zero changes to the other 30 filings or 210 derived/source files.
- Optimized warm request latency with `mtime_ns`-keyed bounded LRU caches and `post_plan` chain reuse, and added deployment hardening (`FINRAG_API_URL`, `FINRAG_ALLOWED_HOSTS`, unauthenticated `GET /health`, dynamic `$PORT` binding in `Dockerfile`).

---

## 4. Verified Metrics (As of 2026-12-27)

| Metric | Verified Value | Source / Evidence |
|---|---:|---|
| Supported companies | **7** Indian Paints & Coatings issuers | `finrag/paints.py`, `GET /api/reports` |
| Active annual reports | **35** (FY2022–FY2026; 9,077 pages; 24,112 chunks) | `data/paints/catalog.json`, `docs/IMPLEMENTATION_REPORT.md` |
| Supported calculation formulas | **20** formulas in `finrag/ratios.py` (1,131 / 1,360 eligible combinations resolvable after targeted refresh) | `finrag/ratios.py`, read-only coverage delta |
| Independent PDFium numeric-token audit | **3,450 / 3,450** tokens verified, **0 issues** | Phase 6 PDFium audit after production refresh |
| Automated backend tests (`pytest`) | **108** tests (see release report for latest run) | `tests/` |
| API regression suite (local mode) | **80/80** development + **20/20** heldout (`MRR=1.0`, `citation_completeness=1.0`, `abstention=1.0`) | `evaluation/development.json`, `evaluation/heldout.json` |
| Development API latency (local, cached) | **19.50 ms** mean / **53.43 ms** p95 (down from 83.05 ms / 249.49 ms pre-optimization) | Post-refresh `evaluation/run` check |
| Heldout API latency (local, cached) | **17.97 ms** mean / **29.04 ms** p95 | Post-refresh `evaluation/run` check |
| Narrative evaluation (local mode) | **27/28** (FY26 gold `14/14`, FY25 blind `6/7`, FY24 final `7/7`) | `evaluation/narrative_*.json` |
| Gap-closure holdout & fresh unseen checks | **22/22** set-match (`21/22` strict order) + **10/10** fresh unseen checks | `evaluation/gap_closure_holdout.json` |
| Production readiness E2E buckets (local) | Calc `35/35`, Comparisons `4/4`, Basis `6/6`, Narrative `5/5`, Context `7/7`, Abstention `8/8`, PDFium citations `28/28` | `evaluation/production_readiness_results.json` |
| Playwright browser tests | **6** tests (check release report for latest run) | `scripts/browser_test.py` |
| Backend peak RSS (all 35 stores cached) | **303.6 MB** (132.4 MB baseline, 198.9 MB after 1 narrative query) | Local `psutil` measurement |

*Explicitly not claimed:* 100% general accuracy, live Gemini quality score on latest code (pending quota-approved run), multi-user load-test scalability, real-time market data, or enterprise compliance.

---

## 5. Resume Entry & Bullets

### Resume Header
**FinRAG — Indian Paints & Coatings Financial Research Assistant** | *Python, FastAPI, LangChain (LCEL), Next.js, TypeScript, NumPy vector search, BGE ONNX, Gemini, Playwright*

### Three Achievement-Focused Bullet Points
- Built a full-stack financial RAG application over **35 official annual reports (7 Indian Paints & Coatings issuers, 24,112 chunks, 9,077 pages)** using FastAPI, LangChain LCEL, BGE-small ONNX embeddings, exact vector search, and Next.js 16, separating deterministic `Decimal` statement calculations from hybrid narrative retrieval with verbatim PDF page citations.
- Eliminated cross-year, reporting-basis, and extraction defects by implementing clause-level issuer-year pairing, basis-compatibility filtering across split report chunks, and regex fixes for wrapped/comma-delimited financial lines—verified across **3,450/3,450** PDFium numeric-token checks (`0` issues), **+20** newly resolvable formula combinations (`1,131/1,360`), and **27/28** local narrative evaluations.
- Achieved **100/100** on authenticated FastAPI SSE regression checks (`MRR=1.0`, `citation_completeness=1.0`) and **3.8×–4.3×** faster warm development latency (`83.05 ms → 19.50 ms` mean; `249.49 ms → 53.43 ms` p95) via `mtime_ns`-keyed bounded caching, backed by **108** pytest tests, **6** Playwright E2E tests, and container-ready health/host configuration for Vercel + Docker hosting.

### LinkedIn / Portfolio Project Description
FinRAG is an industry-specific financial research assistant built for analyzing seven Indian Paints & Coatings companies (Asian Paints, Berger Paints, Kansai Nerolac, Indigo Paints, Akzo Nobel India / JSW Dulux, Shalimar Paints, and Sirca Paints) across 35 pinned annual reports (FY2022–FY2026). Unlike generic PDF chatbots, it routes quantitative questions through a deterministic `Decimal` ledger and ratio engine—enforcing consolidated vs. standalone isolation, exact issuer-year pairing, and unit checks—while sending open explanatory questions to a hybrid semantic/lexical retrieval pipeline (BGE-small ONNX, exact vector search, BM25/RRF, optional MiniLM reranker, and optional Gemini structured quote selection) that verifies every cited excerpt against the source PDF page. Tested with 108 backend tests, 100 authenticated API regression cases, 3,450 independent PDFium token checks, and Playwright end-to-end browser verification.
