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

- **API:** authenticated JSON and SSE endpoints with API keys, OpenAPI documentation and a health and readiness check. A small web page lets people ask without a key.
- **Backend:** Python 3.12, FastAPI, Starlette (`TrustedHostMiddleware`), SSE streaming (`POST /api/ask`), single-process authenticated session/rate-limit middleware (`HttpOnly`, `SameSite=Strict`, `Secure` cookie option, `X-Finrag` CSRF marker, hashed account storage).
- **LLM & Orchestration:** LangChain / LCEL pipeline (`plan → strategy → retrieve → validate → compute → generate → verify → format_response`) with optional Gemini (`gemini-3.1-flash-lite`) structured JSON quote selection (`id` enum + verbatim substring verification).
- **Retrieval & Reranking:** BGE-small-en-v1.5 ONNX embeddings (384-dim), per-filing exact inner-product search (NumPy), optional BM25 + Reciprocal Rank Fusion (`k=60`) and quantized MiniLM ONNX cross-encoder reranking.
- **Financial Calculation Engine:** Deterministic `Decimal` arithmetic (`finrag/ratios.py`) over pinned `data/paints/facts/*.json` ledgers, handling currency/unit conversion (INR crore/lakh/million/thousand), negative/parenthesized figures, non-positive equity/base guards, and conflicting-duplicate rejection.
- **Data Ingestion & Integrity:** Pinned official annual report PDFs verified by SHA-256 (`PyMuPDF` layout extraction + independent `pypdfium2` numeric-token audit); atomic `*.tmp` → `.replace()` writes; offline `scripts/refresh.py` integrity checker.
- **Evaluation & Testing:** `pytest` backend suite, 100-case authenticated FastAPI SSE regression suite (`development` n=80, `heldout` n=20), 28-case narrative evaluation suite, 22-case gap-closure holdout set, 10-case unseen paraphrase check.

---

## 3. Verified Engineering Contributions

- Built and hardened a **dual-path LCEL financial research pipeline** separating deterministic structured-ledger computation from hybrid narrative retrieval, preventing LLM arithmetic hallucination.
- Closed **query-understanding and issuer-year pairing defects**: implemented longest-branch regex metric matching (`_literal_len`), Indian fiscal-year span parsing (`FY2024-25` → FY2025), positional company-year pairing (eliminating Cartesian products), and conservative inflection-safe spelling repair.
- Enforced **reporting-basis integrity** (`basis_compatible`) across structured rows, prose chunks, dangling next-table headings, and split-chunk headers, blocking consolidated prose/table leakage into standalone Indigo FY2026 answers.
- Added **metric-direction-aware interpretation** (`METRIC_DIRECTION` / `METRIC_CONTEXT`) distinguishing numerical rankings (`highest`/`lowest`) from qualitative judgement (`better`) on context-dependent metrics such as debt-to-equity, current ratio, and operating expenses.
- Improved **extraction reliability** in `finrag/ledger.py` for wrapped `other dues`, comma-delimited `depreciation, amortisation and impairment`, margin-prefixed `borrowings`, and missing-value tokens (`Nil`, `N/A`, `-`, `(0)`), then executed a **backup-verified, targeted production refresh** of 5 filings with zero changes to the other 30 filings or 210 derived/source files.
- Optimized warm request latency with `mtime_ns`-keyed bounded LRU caches and `post_plan` chain reuse, and added deployment hardening (exact allowed hosts, unauthenticated `GET /health` and `GET /ready`, a Gradio adapter for the free Hugging Face tier).

---

## 4. Verified Metrics (as of 31 December 2026)

| Metric | Verified value | Evidence |
|---|---:|---|
| Companies and reports | **7** and **35** (FY2022–FY2026, 9,077 pages, 24,112 passages) | `data/paints/catalog.json` |
| Figures equal to an independent PDF reading | **2,778 / 2,778** | `evaluation/accuracy.json` |
| Growth and change figures recomputed from the page | **1,952 / 1,952** | `evaluation/operations_pdf.json` |
| Ledger rows found on their page | **3,478 / 3,478** | `evaluation/page_audit.json` |
| Formula combinations with a result | **1,138 / 1,360** | `evaluation/coverage.json` |
| Backend tests | **340** passed | `tests/` |
| API regression questions | **100 / 100** | `evaluation/results.json` |
| Commentary questions, strict page test | **119 / 130** local, **118 / 130** live Gemini | `evaluation/*_local.json`, `evaluation/*_gemini.json` |
| Peak memory on Linux | **440 MB** | `docs/STORAGE_AND_RECOVERY.md` |

*Explicitly not claimed:* 100% general accuracy, review by a financial analyst, multi-user load-test scalability, real-time market data, or enterprise compliance.

---

## 5. Resume Entry & Bullets

### Resume Header
**FinRAG — Indian Paints & Coatings Financial Research Assistant** | *Python, FastAPI, LangChain (LCEL), FAISS, BGE ONNX, Gemini*

### Three Achievement-Focused Bullet Points
- Built a backend financial RAG engine over **35 official annual reports (7 Indian Paints & Coatings issuers, 24,112 chunks, 9,077 pages)** using FastAPI, LangChain LCEL, BGE-small ONNX embeddings, and exact FAISS vector search, separating deterministic `Decimal` statement calculations from hybrid narrative retrieval with verbatim PDF page citations.
- Eliminated cross-year, reporting-basis, and extraction defects by implementing clause-level issuer-year pairing, basis-compatibility filtering across split report chunks, and regex fixes for wrapped/comma-delimited financial lines—verified by an independent PDF audit in which **2,778 of 2,778** figures matched.
- Achieved **100/100** on authenticated API regression checks (`MRR=1.0`, `citation_completeness=1.0`), backed by **340** pytest tests, and packaged the FastAPI service for the free Hugging Face ZeroGPU tier with a thin Gradio adapter.

### LinkedIn / Portfolio Project Description
FinRAG is an industry-specific financial research assistant built for analyzing seven Indian Paints & Coatings companies (Asian Paints, Berger Paints, Kansai Nerolac, Indigo Paints, Akzo Nobel India / JSW Dulux, Shalimar Paints, and Sirca Paints) across 35 pinned annual reports (FY2022–FY2026). Unlike generic PDF chatbots, it routes quantitative questions through a deterministic `Decimal` ledger and ratio engine—enforcing consolidated vs. standalone isolation, exact issuer-year pairing, and unit checks—while sending open explanatory questions to a hybrid semantic/lexical retrieval pipeline (BGE-small ONNX, exact vector search, BM25/RRF, optional MiniLM reranker, and optional Gemini structured quote selection) that verifies every cited excerpt against the source PDF page. Tested with backend tests, 100 authenticated API regression cases, 1,518 reviewed question cases, and 2,778 figures checked against the PDFs with a second PDF reader.
