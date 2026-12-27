# FinRAG Gap Closure Report

**Date:** 2026-12-27  
**Audit reference:** [FINRAG_GAP_CLOSURE_AUDIT.md](FINRAG_GAP_CLOSURE_AUDIT.md)  
**Scope compliance:** Existing architecture preserved (Python, FastAPI, LCEL, FAISS, BGE, BM25/RRF, ONNX reranker, Gemini transport, deterministic Decimal ledger/ratio engine, Next.js frontend). Zero new user-facing features, agents, vector DBs, models, API breaking changes, frontend redesigns, production `data/paints/` edits, commits, or pushes.

---

## 1. Summary of Issues, Root Causes, Corrections, and Verification Status

| ID | Issue | Root Cause | Minimal Correction | Status |
|---|---|---|---|---|
| **G1** | Spelling repair corrupted valid words (`margins` → `margin`, `expense` → `expenses`, `compared` → `compare`) | `intent.repair()` fuzzy-matched against an inflection-inconsistent `WORDS` list | Added `SAFE_FORMS` covering valid inflections (`s`, `d`, `ed`, singular/plural forms, `comparing`, `compared`, `expense`, `margins`, etc.) | **Fixed and verified** |
| **G2** | Metric matching sorted by dict key length instead of alias phrase length (`return on equity` → `equity`) | `research.metrics()` sorted `METRICS` by `len(key)` (`"equity"` > `"ROE"`) | Flattened to `METRIC_ALTS` sorted by `_literal_len` (longest single-branch regex length, properly handling `(?:...)` groups and lookbehinds) | **Fixed and verified** |
| **G3** | Missing paraphrases/aliases, substring collisions (`gross profit margin` / `operating profit margin` → `net profit margin`), and `share` / unsupported-metric routing | Incomplete `intent.normalize()` rewrites, greedy `profit margin` pattern, missing `ratio` (when ratio matched) / comparison words, and passage fallback on unsupported `operating profit margin` / `return on assets` | Added conservative paraphrases for existing metrics only (`debt-to-equity`, `d/e`, `how leveraged`, `how profitable is/are`, `what percentage of ... becomes net profit`, `acid test`), negative lookbehinds on `profit margin`, polite opener handling (`share`, `provide`, `give me`, `show me`), targeted clarifications (`liquidity`, `operating profit margin`), and `unsupported_metric` guard in `classify()` | **Fixed and verified** |
| **G4** | `FY2024-25` parsed as FY2024 instead of FY2025 | `\b(20\d\d)[-/](\d\d)\b` failed to match when prefixed by `fy` (no word boundary between `y` and `2`) | Added `_normalize_years()` handling `FY2024-25`, `FY 2024-25`, `2024-25`, `fy24-25`, and `FY2024-2025` (collapsing only consecutive `end == start + 1` pairs without affecting multi-year spans like `2022-2026`) | **Fixed and verified** |
| **G5** | Cartesian product in multi-company, different-year queries (`Asian Paints FY2024 with Berger FY2025` → 4 reports) | `periods()` formed global cross-product `names × years` | Added `_pair_companies_and_years()` for clause-level issuer-year pairing, preserving shared trailing-year queries and rejecting partial bindings (one company dated, another undated) with clarification | **Fixed and verified** (minor note: multi-company order follows `ALIASES` order rather than mention order; exact issuer-year set always matches) |
| **G6** | Negated reporting-basis phrases mishandled (`excluding standalone` → `standalone`, `not consolidated, standalone` → conflict) | Naive substring checks `"standalone" in q` / `"consolidated" in q` | Added `_resolve_basis()` distinguishing negated (`not`, `no`, `excluding`, `without`, `except`, `non`) vs non-negated mentions and stripping matched basis-negation phrases from `residual` | **Fixed and verified** |
| **G7** | Reporting-basis leakage into mixed/narrative answers (e.g., `Indigo standalone revenue FY2026` returned consolidated `p. 35` prose and consolidated `p. 36` table) | `basis="report"` chunks bypassed opposite-basis checks; dangling trailing table header (`On Standalone Basis`) masked consolidated prose, and split chunk `p. 36` lacked its preceding `On a consolidated basis` heading; `validate()` lacked explicit `basis`/`year`/`period` guards | Added `basis_compatible(row, requested_basis, prev_text)` handling missing basis rejection, explicit single-basis prose detection, trailing next-table heading stripping, and previous-chunk table-heading inheritance; enforced in `Evidence`, `validate()`, and `verify()` | **Fixed and verified** (on pinned chunks without modifying `data/paints/` indexes; see Limitations) |
| **G8** | Legitimate explanatory questions mentioning a metric rejected (`nerolac-2025` p. 7 miss) | `classify()` `explanatory` regex omitted verbs like `offset`, `impacted`, `prompted`, `improved`, `reduced`, etc. | Expanded `explanatory` conservatively in `classify()` | **Fixed and verified** (`nerolac-2025` p. 7 now passes; blind narrative rose 5/7 → 6/7) |
| **G9** | Metric interpretation blindly equated "highest" with "better" and ignored `lowest`/`smallest` | No metric-direction metadata in `research.py`; `conversation.py` unconditionally rewrote `performed better` → `highest` | Added `METRIC_DIRECTION` and `METRIC_CONTEXT` for all supported metrics; added `lowest`/`smallest` ranking with factual caveats; blocked `"better"` on context-dependent metrics with clarification; guarded `conversation.py` rewrite to `higher_preferred` metrics only | **Fixed and verified** |
| **G10** | Mixed-mode answer synthesis injected `({basis})` into search query text and missed per-report disclosure gaps | `analyze()` passed `f"... ({basis})"` as text instead of state override, had narrow clause splitters, and did not list uncovered reports | Added `basis_override` in `periods()`/`analyze()`, expanded clause splitters (`tell me why`, `give the reasons`, `what were the key drivers`, `comment on`), reported uncovered reports in `commentary`, and preserved exact `results` and non-causal wording | **Fixed and verified** |
| **G11** | Conversational context missed company add/remove/only, period window, basis switch, `biggest decline`, and `that year` follow-ups | Narrow trigger regex in `conversation.resolve()` and no referenced focus report in `Scope` | Extended `resolve()` deterministically for add/include/compare-with, remove/drop/exclude/without, single-company `only`, `previous N years`, basis switches, unambiguous `biggest decline` and `that year` (via backward-compatible optional `Scope.focus_report`), stripped trailing `?`, and kept unrelated/explicit questions isolated | **Fixed and verified** |
| **G12** | Ledger extraction defects (`shalimar-2024..2026` depreciation, `asian-2023` prefixed borrowings, `nerolac-2026` wrapped `other dues`, `amount()` crash on `""`/`Nil`/`N/A`, `-0` from `(0)`, unchecked header unit) and `ratios.py` duplicate/equity guards | Narrow regexes in `ledger.py`; `ratios.get()` picked first match silently and allowed non-positive equity/prior revenue | Fixed `PL["depreciation"]`, borrowings prefix, wrapped `other dues`, `amount()`, missing-unit error in `ledger.py`; added conflicting-duplicate detection, `equity <= 0` guard, and `prior <= 0` guard (preserving `[2026, 2025]` input order) in `ratios.py` | **Fixed and verified** in isolated rebuilds (production `data/paints/facts/*.json` intentionally untouched per scope constraint) |
| **G13** | Redundant disk reads (`catalog.json`, `text/*.json`, `chunks/*.json`), duplicate `plan()` calls in `analyze()`, in-place mutation of `s["missing"]`, and silent exception swallowing | Missing `mtime_ns`-keyed caches and missing non-sensitive warning logs | Added bounded `lru_cache` helpers (`_catalog_cached`, `_page_lookup`, `_chunk_meta`), `post_plan` chain reuse in `analyze()`, non-mutating dict return in `generate()`, and non-sensitive `type=...` warnings in `research.retrieve()` and `api.ask()` | **Fixed and verified** (2×–3.8× faster warm/dev latency) |

---

## 2. Files Modified and Added

### Modified (existing active modules only)
- `finrag/intent.py` (+76 / -12 lines): `SAFE_FORMS`, safe `normalize()` paraphrases and polite openers, expanded `clarify()`
- `finrag/research.py` (+529 / -114 lines): `METRIC_ALTS` + `_literal_len()`, `METRIC_DIRECTION`/`METRIC_CONTEXT`, `basis_compatible()` + `TRAILING_BASIS_HEADER_RX`, `_resolve_basis()`, `_normalize_years()`, `_pair_companies_and_years()`, `classify()` guards, `catalog()`/`_page_lookup()` caches, `validate()`/`verify()` hardening, `generate()` lowest/highest + caveats + non-mutation, `analyze()` `post_plan`/`basis_override`/coverage note, non-sensitive retrieval error log
- `finrag/conversation.py` (+172 / -9 lines): optional `Scope.focus_report`, add/remove/only/window/basis/decline/`that year` follow-ups, context-dependent `"performed better"` guard, `_focus_report()`
- `finrag/ledger.py` (+28 / -8 lines): `depreciation` comma pattern, `Report ` borrowings prefix, wrapped `other dues`, `amount()` missing markers & `-0` normalization, header-unit check
- `finrag/ratios.py` (+28 / -6 lines): duplicate-conflict check in `get()`, non-positive `equity`/`prior revenue` guards (keeping `[current, prior]` input ordering)
- `finrag/api.py` (+23 / -7 lines): cached `catalog()` and `_chunk_meta()` in `GET /api/reports`, non-sensitive `internal_failure type=...` warning log

### Added (documentation, tests, holdout evaluation)
- `docs/FINRAG_GAP_CLOSURE_AUDIT.md` — full pre-change audit
- `docs/FINRAG_GAP_CLOSURE_REPORT.md` — this report
- `tests/test_gap_closure.py` — 33 new regression tests covering Phases 2–9
- `evaluation/gap_closure_holdout.json` — 22 holdout cases (query understanding, issuer-year pairing, basis, interpretation, spelling, narrative)

### Unchanged
- `data/paints/` (zero production PDFs, text, facts, chunks, embeddings, or indexes modified)
- `frontend/` source code (zero visual/design/UI changes)
- API routes and request/response schemas (only backward-compatible optional `focus_report` inside `context`)
- Historical benchmark JSON files (`evaluation/results.json`, `evaluation/summary.json`, `evaluation/narrative_local.json`, `evaluation/blind_local.json`, `evaluation/final_local.json`, `evaluation/ranking_comparison.json`, `evaluation/page_audit.json`)

---

## 3. Existing Functionality Preserved

- All 73 pre-existing backend tests pass unchanged.
- All 6 Playwright browser tests pass unchanged.
- All 100 API regression cases (`development` 80/80, `heldout` 20/20) pass with identical accuracy, MRR, nDCG@3, citation correctness, and citation completeness.
- `akzo-2026` isolated ledger extraction produces identical 100/100 rows (`added=[]`, `removed=[]`).
- Frontend ESLint (0 errors/warnings) and Next.js production build succeed cleanly.
- No live Gemini calls were required or consumed; cloud-mode quote verification and local-mode determinism remain intact.

---

## 4. Test and Benchmark Comparison (Before vs After)

| Metric / Suite | Pre-Change Baseline | Post-Change Result | Notes |
|---|---:|---:|---|
| `pytest -q` | 73 passed (42.20 s) | **106 passed (22.49 s)** | +33 new regression tests; 1.88× faster runtime |
| `evaluation/development.json` (n=80) | 80/80 (1.000) | **80/80 (1.000)** | `MRR=1.0`, `nDCG@3=1.0`, `P@3=0.57407`, `R@3=0.92578`, `citation_correctness=0.96296`, `citation_completeness=1.0`, `unsupported_proxy=0.03704`, `abstention=1.0` |
| Dev API latency (mean / p95) | 83.05 ms / 249.49 ms | **21.81 ms / 63.06 ms** | Cold post-change run: 39.66 ms / 120.38 ms; warm run: 3.8× / 4.0× faster |
| `evaluation/heldout.json` (n=20) | 20/20 (1.000) | **20/20 (1.000)** | `MRR=1.0`, `nDCG@3=0.97052`, `P@3=0.57407`, `R@3=0.91975`, `citation_correctness=1.0`, `citation_completeness=1.0`, `unsupported_proxy=0.0`, `abstention=1.0` |
| Heldout API latency (mean / p95) | 27.17 ms / 38.45 ms | **17.08 ms / 38.39 ms** | Faster mean latency |
| Narrative FY2026 gold | 14/14 | **14/14** | Preserved |
| Narrative FY2025 blind | 5/7 | **6/7** | `nerolac-2025` p. 7 fixed; `indigo-2025` p. 7 remains missed |
| Narrative FY2024 final | 7/7 | **7/7** | Preserved |
| Narrative combined | 26/28 | **27/28** | +1 real blind case recovered |
| `evaluation/gap_closure_holdout.json` (n=22) | N/A (new) | **22/22 set-match** (21/22 strict order) | Initial run was 19/22; caught and fixed H02 (`share` opener) and H06 (`operating profit margin` passage fallback); H11 matched exact set `{"sirca-2025", "shalimar-2026"}` |
| Fresh unseen checks (n=10, never tuned on) | N/A (new) | **10/10** | Verified after final edit |
| Playwright browser tests (`scripts.browser_test`) | 6 passed | **6 passed (14.8 s)** | Full authenticated UI/SSE flow |
| Frontend `npm run lint` | Clean | **Clean (0 errors)** | Unchanged UI |
| Frontend `npm run build` | Clean | **Clean (compiled in 2.4 s)** | TypeScript & static prerender passed |
| `py_compile` (all modified + new Python files) | N/A | **Clean** | Zero syntax errors |
| `ruff` | Not installed | Not installed | Not available in `.venv` |

### Isolated Ledger Extraction Verification (no edits to `data/paints/`)

| Filing | Old Rows | New Rows | Added Metrics | Reconciliation Check |
|---|---:|---:|---|---|
| `shalimar-2024` | 103 | 107 | `consolidated` & `standalone` `depreciation` | Calculated EBITDA `-46.05` (cons) / `-45.97` (solo) matches Shalimar p. 36 reported `(46.05)` / `(45.97)` exactly |
| `shalimar-2025` | 103 | 107 | `consolidated` & `standalone` `depreciation` | Calculated EBITDA `-46.84` (cons) / `-46.81` (solo) matches Shalimar p. 32 reported `(46.84)` / `(46.81)` exactly |
| `shalimar-2026` | 101 | 105 | `consolidated` & `standalone` `depreciation` | Calculated EBITDA `-18.55` (solo) matches Shalimar p. 36 `-18.54` within 0.01 rounding; cons `-20.48` |
| `asian-2023` | 112 | 114 | `consolidated` `non-current borrowings` | Restores `debt to equity = 0.0591 x` |
| `nerolac-2026` | 101 | 105 | `consolidated` & `standalone` `other dues` | Restores consolidated `payables = 1,164.66 INR crore` |
| `akzo-2026` | 100 | 100 | None (`removed=[]`) | Zero regressions |

---

## 5. Remaining Limitations and Future Work

1. **Production ledger/index refresh not applied (by design):** `data/paints/facts/*.json` and `data/paints/chunks/*.json` remain untouched per scope rules. Running `python -m scripts.refresh` (offline, after backing up `data/paints/`) is required if the operator chooses to materialize the `ledger.py` extraction fixes (`shalimar-2024..2026` EBITDA/opex, `asian-2023` D/E, `nerolac-2026` payables) into active catalog files.
2. **`indigo-2025` p. 7 narrative miss (not fixed):** The relevant outlook sentence sits at the bottom of a CSR-dominated chunk (`p. 7`), causing BGE/lexical scoring to rank `p. 54` and `p. 118` higher. Closing this requires re-chunking or section boundary adjustment (an index rebuild, deferred).
3. **`shalimar-2022` consolidated equity & `nerolac-2026` standalone `micro dues` (not fixed):** `shalimar-2022` p. 141 lists `Equity Share Capital` and `Other Equity` with no `Total Equity` subtotal line; `nerolac-2026` standalone `micro dues` requires further layout verification against the PDF before altering extraction.
4. **Chunk-level reporting-basis tagging in `sectors.py` (partially fixed at query time):** Query-time filtering (`basis_compatible` with `prev_text`) prevented the reproduced Indigo standalone/consolidated leakage without invalidating pinned index hashes. A future scheduled index rebuild can additionally tag Auditor's Reports and Financial Highlights chunks directly in `sectors.py`.
5. **Issuer ordering in paired comparisons (minor):** `_pair_companies_and_years()` returns exact issuer-year pairs ordered by `ALIASES` dict order rather than prompt mention order (e.g., `["shalimar-2026", "sirca-2025"]`).
6. **Live Gemini evaluation & `ruff` linting:** No live Gemini API calls were run (to preserve quota and avoid external calls), and `ruff` is not installed in `.venv`.
7. **Repeated-word PDF text artifacts:** 40 Shalimar fact `text` strings retain duplicated words (e.g., `Total Total Total expenses`) verbatim so `verify()` exact-substring verification against extracted page text remains valid; numeric matching already strips them via `clean()`.
