# FinRAG Gap Closure Audit

**Date:** 2026-12-27  
**Scope:** Existing Indian Paints & Coatings FinRAG pipeline (`finrag/` active modules, `evaluation/`, `tests/`, `scripts/`).  
**Constraint:** No new user-facing features, no new vector database/model/agent/framework, no production data edits in `data/paints/`, no API contract breakage, no frontend redesign, no commits/pushes.

---

## 1. Repository Architecture Trace (Actual Execution Paths)

Active execution path verified from imports:

- **CLI (`finrag/__main__.py`)** → `finrag/research.py:ask`
- **HTTP/SSE API (`finrag/api.py`)** → `finrag/access.py`, `finrag/conversation.py:{resolve, scope_for}`, `finrag/research.py:ask`, `finrag/provider.py`
- **LCEL pipeline (`finrag/research.py`)**: `plan` (`understand` → `companies` → `metrics` → `periods` → `classify`) → `strategy` → `retrieve` (`Evidence` retriever using FAISS + optional BM25/RRF/ONNX cross-encoder in `finrag/ranking.py`) → `validate` → `compute` (`finrag/ratios.py:calculate`) → `generate` (local extractive or `finrag/provider.py:generate` Gemini JSON quote selection) → `verify` → `format_response`
- **Mixed numeric + narrative (`finrag/research.py:analyze`)**: regex split → separate `chain.invoke` calls for numeric rows and narrative passages
- **Ingestion/Ledger (`finrag/paints.py`, `finrag/sectors.py`, `finrag/ledger.py`, `finrag/disclosures.py`, `finrag/paint_index.py`, `scripts/refresh.py`)**
- **Legacy pre-paints modules** (still imported by older tests and `Encoder` in `finrag/index.py`): `query.py`, `finance.py`, `rag_chain.py`, `retrievers.py`, `statements.py`, `narrative.py`, `answers.py`, `extract.py` — not on the active paints execution path; left untouched except where shared.

---

## 2. Pre-Change Baseline

| Check | Baseline Result |
|---|---|
| `pytest -q` | **73 passed** in 42.20 s |
| `evaluation/summary.json` (dev, n=80) | `answer=1.0`, `numerical=1.0`, `abstention=1.0`, `P@3=0.57407`, `R@3=0.92578`, `MRR=1.0`, `nDCG@3=1.0`, `context_precision=0.96296`, `citation_correctness=0.96296`, `citation_completeness=1.0`, `unsupported_proxy=0.03704`, mean latency 83.05 ms, p95 249.49 ms |
| `evaluation/summary.json` (heldout, n=20) | `answer=1.0`, `numerical=1.0`, `abstention=1.0`, `P@3=0.57407`, `R@3=0.91975`, `MRR=1.0`, `nDCG@3=0.97052`, `context_precision=1.0`, `citation_correctness=1.0`, `citation_completeness=1.0`, `unsupported_proxy=0.0`, mean latency 27.17 ms, p95 38.45 ms |
| `evaluation/narrative_local.json` (FY2026 gold) | **14/14** |
| `evaluation/blind_local.json` (FY2025 regression) | **5/7** (misses: `indigo-2025` p. 7, `nerolac-2025` p. 7) |
| `evaluation/final_local.json` (FY2024 fresh) | **7/7** |
| `evaluation/ranking_comparison.json` (baseline mode) | 26/28, nDCG@3 0.88903, MRR 0.875, p95 282.96 ms |
| `evaluation/page_audit.json` | 3,432 checked, **0 issues** |
| `ruff` | Not installed in `.venv` |

---

## 3. Identified Gaps and Defects

### G1 — Spelling repair corrupts valid morphological word forms
- **Severity:** High (Phase 2)
- **Location:** `finrag/intent.py:22-56` (`WORDS`, `repair`, `normalize`)
- **Reproduction:**
  - `normalize("What factors supported the outlook for improving margins?")` → `margins` changed to `margin`.
  - `normalize("Asian Paints employee benefit expense FY2025")` → `corrections=(('expense', 'expenses'),)`.
  - `normalize("Asian Paints revenue compared to Berger FY2025")` → `corrections=(('compared', 'compare'),)`.
- **Root cause:** `repair()` applies one-edit fuzzy matching against a small singular/plural-inconsistent `WORDS` list (`margin` present, `margins` absent; `expenses` present, `expense` absent; `compare` present, `compared` absent).
- **Expected behaviour:** Only genuine misspellings (e.g., `reveneu`, `revnue`, `proftability`, `inventroy`, `compair`) are repaired; valid English inflections remain untouched.
- **Proposed minimal correction:** Guard `repair()` against valid singular/plural/past-tense forms of `WORDS` and common financial vocabulary (e.g., skip when `word` is in an explicit safe set or `word` is `w + 's'`, `w + 'd'`, `w + 'ed'`, `w[:-1]` of a word in `WORDS`).
- **Regression risk:** Low; existing tests (`reveneu`, `compair`) remain covered.

### G2 — Metric matching sorts by dict key length instead of alias length
- **Severity:** Critical (Phase 2)
- **Location:** `finrag/research.py:123-128` (`metrics`)
- **Reproduction:**
  - `plan({"question": "Asian Paints return on equity for FY2025", "keys": ["asian-2026"]})` → `kind='none'`, `metrics=['equity']`, `unresolved=['return']`.
- **Root cause:** `sorted(METRICS.items(), key=lambda x: -len(x[0]))` puts `"equity"` (6 chars) before `"ROE"` (3 chars), so `"equity"` consumes the tail of `"return on equity"`.
- **Expected behaviour:** Longer alias phrases match before shorter substrings (`"return on equity"` → `ROE`, `"return on capital employed"` → `ROCE`, `"revenue from operations"` → `revenue`, etc.).
- **Proposed minimal correction:** Flatten `(metric_name, alias_pattern)` pairs and match sorted by descending pattern length (skipping overlapping already-matched spans).
- **Regression risk:** Low–medium; must verify `"net profit margin"` vs `"PAT"` vs `"revenue"` vs `"revenue growth"` order remains exact.

### G3 — Missing paraphrases, aliases, and substring collisions in metric parsing
- **Severity:** Critical (Phase 2)
- **Location:** `finrag/intent.py:59-75`, `finrag/research.py:33-68, 123-134`
- **Reproduction:**
  - `"What was the debt-to-equity ratio of Asian Paints in FY2025?"` → `kind='none'`, `unresolved=['ratio']`
  - `"Asian Paints d/e FY2025"` → `kind='none'`, `metrics=[]`, `unresolved=['d', 'e']`
  - `"How leveraged was Asian Paints in FY2025?"` → `kind='none'`, `metrics=[]`, `unresolved=['leveraged']`
  - `"How profitable is Asian Paints?"` → `kind='none'`, `metrics=[]`, `unresolved=['profitable']`
  - `"What percentage of its revenue becomes net profit?"` → `kind='none'`, `metrics=['revenue', 'PAT']`, `unresolved=['becomes']`
  - `"Asian Paints gross profit margin FY2025"` → `kind='none'`, `metrics=['net profit margin']`, `unresolved=['gross']` (wrong metric!)
  - `"Asian Paints operating profit margin FY2025"` → `kind='none'`, `metrics=['net profit margin']`, `unresolved=['operating']` (wrong metric!)
  - `"Asian Paints acid test ratio FY2025"` → `kind='none'`, `metrics=[]`
  - `"Asian Paints depreciation and amortisation FY2025"` → `kind='none'`, `unresolved=['amortisation']`
  - `"What about Asian Paints revenue in FY2024 vs FY2025?"` → `kind='none'`, `unresolved=['about']`
  - `"Asian Paints debt to equity higher or lower vs Berger FY2025"` → `kind='none'`, `unresolved=['higher', 'lower']`
- **Root cause:** Incomplete alias patterns for existing supported metrics, `"profit margin"` inside `"net profit margin"` greedily matching `"gross profit margin"` and `"operating profit margin"`, `normalize()` missing `"is"`/`"are"` in `"how profitable is"`, and `vocabulary` missing neutral interrogative/comparison words (`ratio` when a ratio metric matched, `about`, `higher`, `lower`, `compared`).
- **Expected behaviour:** Unambiguous paraphrases map to the exact existing metric; unsupported metrics (`operating profit margin`, `total debt`, `return on assets`) abstain cleanly with helpful clarification instead of matching the wrong metric; ambiguous concepts (`liquidity`, `better`) prompt clarification.
- **Proposed minimal correction:** Minimal alias/normalization additions strictly for existing `FORMULAS`/`METRICS` keys; prevent `"net profit margin"` from matching `"gross profit margin"` or `"operating profit margin"`; strip `"ratio"` from `unresolved` only when a ratio metric was already matched; clarify ambiguous `"liquidity"` and unsupported `"operating profit margin"`.
- **Regression risk:** Medium; test all existing abstention cases (`profit`, `Q1 revenue`, `revenue per employee`, `forecast`, `P/E`).

### G4 — `FY2024-25` fiscal-year range parsed as FY2024 (off by one year)
- **Severity:** Critical (Phase 3)
- **Location:** `finrag/research.py:137-140` (`periods`)
- **Reproduction:**
  - `plan({"question": "Asian Paints revenue FY2024-25", "keys": ["asian-2026"]})` → `keys=['asian-2024']` (WRONG; FY2024-25 ends March 2025 → `asian-2025`).
  - Compare `"Asian Paints revenue 2024-25"` → `keys=['asian-2025']`.
- **Root cause:** `r"\b(20\d\d)[-/](\d\d)\b"` requires a word boundary before `2024`, which fails inside `fy2024-25` because `y` and `2` are both word characters.
- **Expected behaviour:** `FY2024-25`, `FY 2024-25`, `2024-25`, `FY2024-2025`, and `fy24-25` all resolve to `2025`.
- **Proposed minimal correction:** Match optional `fy\s*` prefix before `(20\d\d|\d{2})[-/](?:20)?(\d{2})\b` (without conflicting with `2022 to 2026` or `2022-2026` multi-year spans where the second year is a full 4-digit year > first year + 1!).
- **Regression risk:** Low; explicitly verify `"FY2022-2026"` vs `"FY2024-25"` vs `"2022 to 2026"`.

### G5 — Cartesian product in multi-company, different-year queries
- **Severity:** Critical (Phase 3)
- **Location:** `finrag/research.py:137-170` (`periods`)
- **Reproduction:**
  - `plan({"question": "Compare Asian Paints FY2024 with Berger Paints FY2025 revenue", "keys": ["asian-2026"]})` → `keys=['asian-2024', 'asian-2025', 'berger-2024', 'berger-2025']` (4 reports instead of 2!).
  - Same for `"Asian Paints revenue in FY2024 and Berger revenue in FY2025"` and `"Compare FY2024 Asian Paints and FY2025 Berger revenue"`.
- **Root cause:** `periods()` collects global sets `names` and `years` independently and emits `[f"{c}-{y}" for c in names for y in years]`.
- **Expected behaviour:** Pair each company with its explicitly scoped year(s) (`['asian-2024', 'berger-2025']`). Use shared years only when years apply to the whole comparison (e.g. `"Compare Asian Paints and Berger in FY2024 and FY2025"`). Never silently copy one company's explicit year onto another company that lacks a year; mark invalid/ambiguous and ask for clarification.
- **Proposed minimal correction:** Add clause/positional issuer-year binding inside `periods()` using existing `ALIASES` and year regexes, preserving shared-period behavior and single-company ranges.
- **Regression risk:** Medium; verify all existing multi-year, cross-company, `"Akzo Nobel FY2025 and JSW Dulux FY2026"`, `"all seven companies"`, and `"last three years"` queries.

### G6 — Negated reporting-basis phrases mishandled
- **Severity:** High (Phase 2 / Phase 4)
- **Location:** `finrag/research.py:165-169` (`periods`)
- **Reproduction:**
  - `"Asian Paints revenue FY2025 excluding standalone"` → `basis='standalone'` (opposite of user intent!).
  - `"Berger revenue FY2025, not consolidated, standalone"` → `invalid=True`.
- **Root cause:** Simple substring check `"standalone" in q` ignores negation prefixes (`not`, `excluding`, `without`).
- **Expected behaviour:** Detect negated basis mentions before determining active `basis` and conflicting-basis `invalid` state.
- **Proposed minimal correction:** Check non-negated vs negated matches of `standalone`/`consolidated` using a small regex helper in `periods()`.
- **Regression risk:** Low.

### G7 — Reporting-basis leakage in narrative & mixed-mode retrieval
- **Severity:** Critical (Phase 4)
- **Location:** `finrag/research.py:345-360` (`Evidence._get_relevant_documents`), `490-505` (`validate`), `670-715` (`analyze`); `finrag/sectors.py:25-52` (`section`)
- **Reproduction:**
  - `ask("Indigo standalone revenue FY2026 and explain why", ["indigo-2026"])` returns:
    - Row: `indigo-2026 p. 125 basis=standalone` (`1,330.1182 INR crore`)
    - Passage: `indigo-2026 p. 35 basis=report` — *"The Company concluded the year with a net revenue from operations of H 1,405.02 Crores on a consolidated basis."*
  - Across the 35 pinned chunk stores, **824** chunks labeled `basis='report'` mention standalone-only and **239** mention consolidated-only (including standalone/consolidated Independent Auditor's Reports and Financial Highlights).
- **Root cause:**
  1. `Evidence` and `validate()` accept any `basis="report"` chunk without inspecting whether its text explicitly scopes it exclusively to the opposite basis.
  2. `analyze()` appends raw `({basis})` into the narrative prompt string (polluting retrieval terms) rather than filtering basis incompatibility.
  3. `validate()` does not explicitly reject missing `basis` metadata on rows or passages (relies on `KeyError`/membership).
- **Expected behaviour:** Standalone queries/calculations must exclude unambiguously consolidated-only disclosures; consolidated queries/calculations must exclude unambiguously standalone-only disclosures; genuinely report-wide disclosures (neither basis specified, or explicitly comparative mentioning both) remain eligible; missing basis metadata is rejected rather than silently treated as a match.
- **Proposed minimal correction:** Add deterministic `basis_compatible(row, requested_basis)` in `finrag/research.py` enforced in `Evidence._get_relevant_documents()`, `validate()`, and `verify()`, and pass `basis` cleanly in `analyze()` without polluting the narrative query string. Leave `sectors.py` unchanged for pinned layout-2 compatibility (since `scripts/refresh.py` hashes chunk metadata against `catalog.json`/indexes — altering `sectors.py` would mark all 35 existing production indexes stale).
- **Regression risk:** Medium; re-verify all 28 narrative eval cases (`narrative_local`, `blind_local`, `final_local`) and mixed tests.

### G8 — Legitimate explanatory questions mentioning a metric rejected (`nerolac-2025` miss)
- **Severity:** High (Phase 2 / Phase 6)
- **Location:** `finrag/research.py:173-220` (`classify`)
- **Reproduction:**
  - `plan({"question": "What offset the benefit of declining crude oil prices for raw material costs?", "keys": ["nerolac-2025"]})` → `kind='none'` (`metrics=['raw materials']`, `unresolved=['benefit', 'crude', 'declining', 'offset', 'oil', 'prices']`).
  - Causes the real `nerolac-2025` p. 7 abstention failure in `evaluation/blind_local.json`.
- **Root cause:** `explanatory` regex omits common causal/effect verbs (`offset`, `raised`, `lowered`, `improved`, `reduced`, `impacted`, `influenced`, `hurt`, `helped`, `weighed`, `prompted`), and the `startswith(("what ", ...))` fallback only triggers when `not s["metrics"]`.
- **Expected behaviour:** Explanatory questions mentioning a supported metric route to `passage` when relevant domain terms exist.
- **Proposed minimal correction:** Expand `explanatory` conservatively with factual effect/driver verbs (`offset`, `impacted`, `influenced`, `prompted`, `weighed`, `helped`, `hurt`, `raised`, `lowered`, `reduced`, `improved`, `boosted`, `pressure`, `benefited`) without admitting unsupported numeric requests.
- **Regression risk:** Low; re-verify all 100 API cases (especially abstentions) and 28 narrative cases.

### G9 — Metric interpretation blindly assumes "higher = better"
- **Severity:** High (Phase 5)
- **Location:** `finrag/research.py:576-594` (`generate`), `finrag/conversation.py:34` (`resolve`)
- **Reproduction:**
  - `ask("Which company had the highest operating expenses in FY2025?", ["asian-2025"])` outputs `"Highest available individual year · asian-2025"` with no revenue/scale context note.
  - `ask("Which company had the lowest debt to equity in FY2025?", ["asian-2025"])` returns NO summary line (`lowest` ignored).
  - `conversation.resolve("Which one performed better?", ["sirca-2026"], Scope(reports=["asian-2026", "berger-2026"], metrics=["debt to equity"], basis="consolidated"))` rewrites `"performed better"` to `"highest"` — declaring the *highest* debt-to-equity company to have performed "better"!
- **Root cause:** No metric-direction metadata; `highest|strongest|largest` unconditionally picks `max(...)`, `lowest|smallest` is ignored, and `conversation.py` unconditionally maps `"performed better"` to `"highest"`.
- **Expected behaviour:** Distinguish numerical ranking (`Highest`/`Lowest`) from qualitative judgement (`better`); annotate context-dependent metrics (`debt to equity`, `current ratio`, `quick ratio`, `inventory turnover`, `payables turnover`, `cash conversion cycle`, `operating expenses`, etc.) with concise factual caveats; clarify or avoid picking a winner when `"better"` is applied to a context-dependent metric.
- **Proposed minimal correction:** Add `METRIC_DIRECTION` and concise `METRIC_CONTEXT` notes in `finrag/research.py` covering existing supported metrics only; handle `lowest|smallest` cleanly; guard `conversation.py` so `"performed better"` only maps to `"highest"` for unambiguously higher-preferred metrics.
- **Regression risk:** Low; `test_conversation.py` uses `net profit margin` (higher-preferred) and continues to pass with context caveat.

### G10 — Mixed-mode answer synthesis gaps & query pollution
- **Severity:** High (Phase 6)
- **Location:** `finrag/research.py:670-718` (`analyze`)
- **Reproduction:**
  - `analyze()` appends `({basis})` to the narrative prompt text, adding `consolidated`/`standalone` as a required/scoring lexical token.
  - Does not split on `"and tell me why"`, `"and give reasons"`, `"and comment on"`, `"what were the key drivers"`.
  - Does not explicitly note per-report disclosure gaps when one report in a comparison returns passages and another does not.
  - Calls `plan()` redundantly inside `chain.invoke()`.
- **Root cause:** Minimal string-template handoff between numeric and narrative calls.
- **Expected behaviour:** Clean sequence: retrieve/validate financial rows → compute deterministically → retrieve/validate compatible disclosures for matching company/period/basis → present reported facts, calculated findings, management disclosures, and non-causal/comparability notes clearly separated, reporting missing disclosures per company/year.
- **Proposed minimal correction:** Extend splitter regex slightly; pass `basis` through state override instead of injecting `({basis})` into query text; note reports lacking supporting disclosures; keep `results` identical to pure numeric run; keep frontend response fields (`answer`, `results`, `sources`, `missing`, `kind`, `commentary`) unchanged.
- **Regression risk:** Low; verify `tests/test_mixed.py` and `frontend/app/answer.tsx` compatibility.

### G11 — Conversational context resolver misses common follow-up operations
- **Severity:** High (Phase 7)
- **Location:** `finrag/conversation.py:12-57` (`Scope`, `resolve`, `scope_for`)
- **Reproduction:** All of the following failed to resolve against `Scope(reports=["asian-2026", "berger-2026"], metrics=["revenue"], basis="consolidated")`:
  - `"Now include Nerolac"`, `"Add Nerolac"`, `"Include Nerolac"`
  - `"Remove Berger"`, `"Drop Berger"`, `"Without Berger"`
  - `"Only Asian Paints"`
  - `"Show only the previous three years"`, `"Last three years"`, `"Previous 3 years"`
  - `"Switch to standalone"`
  - `"Explain the biggest decline"`
  - `"What did management say about that year?"`
  - `"Now compare with Shalimar"`
- **Root cause:** Narrow trigger regex in `resolve()` lacks add/remove/filter-company, period-window, basis-switch, and referenced-finding patterns; `Scope` stores no reference to prior comparative findings (`biggest decline` / year).
- **Expected behaviour:** Follow-ups modify only the relevant dimension while preserving unmentioned constraints; unrelated standalone questions never inherit stale context; explicit instructions in the latest question always override context; ambiguous references trigger clarification.
- **Proposed minimal correction:** Expand `resolve()` deterministically for company add/remove/filter, period updates, basis switches, and optional `focus_report` (stored backwards-compatibly in `Scope` with default `None`, populated in `scope_for()` only when a single unambiguous decline/endpoint exists). Clean trailing `?` before appending `basis`/`metrics`.
- **Regression risk:** Medium; verify `resolve("revenue", selection, context) == ("revenue", selection)` and unrelated queries (`"What is the weather today?"`, `"Indigo cash conversion cycle FY2025"`).

### G12 — Financial extraction defects in `ledger.py` and guard gaps in `ratios.py`
- **Severity:** High (Phase 8)
- **Location:** `finrag/ledger.py:21, 55-68, 125-155`; `finrag/ratios.py:33-46, 68-85`
- **Reproduction:**
  - `shalimar-2024`, `shalimar-2025`, `shalimar-2026` P&L lines read `Depreciation, amortisation and impairment expense 36 19.57 15.78` — missed by `PL["depreciation"] = r"^(?:\(\w\) |\d\. )?depreciation and amorti[sz]ation"`, leaving `EBITDA`, `EBITDA margin`, and `operating expenses` missing across 6 report-bases (18 combinations).
  - `asian-2023` p. 189 consolidated Balance Sheet line reads `Report Borrowings 16 76.15 44.54` — missed by borrowings regex lacking optional `Report ` prefix, leaving `debt to equity` missing.
  - `nerolac-2026` p. 338 splits `Total Outstanding dues of creditors other than Micro Enterprises` across two lines — missed by single-line `other dues` regex.
  - `amount("")`, `amount("N/A")`, `amount("Nil")` raise `InvalidOperation` instead of returning `None`; `amount("(0)")` returns `Decimal('-0')`.
  - `records()` does `re.search("crore|lakh|million|thousand", head)[0]` (crashes with `TypeError` if header lacks a unit).
  - `ratios.py:calculate()` `get()` uses `next(...)` without checking for duplicate conflicting rows; `debt to equity` does not guard `equity <= 0`.
  - Note: **40** facts in `shalimar-2024/2025/2026` preserve repeated PDF words (`Total Total Total Total Total expenses ...`) inside `r["text"]` intentionally because `verify()` requires exact substring match in page text; regex matching already strips them via `clean()`. Do not alter `r["text"]` or production `data/paints/` files.
  - Note: `shalimar-2022` consolidated p. 141 lists `Equity Share Capital` + `Other Equity` with no `Total Equity` subtotal line — documented as a remaining extraction limitation rather than fabricating unverified subtotals without explicit approval/rebuild.
- **Expected behaviour:** Accurate extraction on isolated rebuilds, `None` for blank/missing markers (never `0`), explicit error on missing header unit, duplicate conflict detection and non-positive-equity guard in `calculate()`.
- **Proposed minimal correction:** Minimal regex and validation fixes in `finrag/ledger.py` and `finrag/ratios.py`; test on isolated temp rebuilds without overwriting `data/paints/`.
- **Regression risk:** Low; existing `page_audit.json` (3,432/3,432) and `test_isolated_refresh` (`akzo-2026`) stay identical.

### G13 — Redundant I/O, redundant `plan()` calls, state mutation, and silent exception swallowing
- **Severity:** Medium (Phase 9)
- **Location:** `finrag/research.py:310-315, 475-485, 490-505, 570, 625-640, 670-718`; `finrag/api.py:60-85, 154-165`
- **Root cause:**
  - `catalog.json` is read and parsed from disk in every `Evidence._get_relevant_documents()` call AND again in `validate()`, and again in `GET /api/reports`.
  - `text/{key}.json` (large JSON) is re-read and re-parsed from disk on every `verify()` call.
  - `chunks/{key}.json` is re-read for all 35 reports on every `GET /api/reports` call.
  - `analyze()` calls `plan()` once and then `chain.invoke()` runs `plan()` a second time.
  - `generate()` mutates `s["missing"]` in place.
  - `retrieve()` catches `(OSError, ValueError, RuntimeError)` and silently returns `[]` with no log; `api.py` catches `Exception` with no error-type log.
- **Proposed minimal correction:** Bounded `(mtime_ns)`-keyed `lru_cache` helpers for `catalog.json`, `chunks/{key}.json` metadata/counts, and `text/{key}.json` page lookup dict; run post-`plan` chain directly in `analyze()` when already planned; avoid mutating `s`; emit non-sensitive structured warnings on swallowed failures.
- **Regression risk:** Low; verify `test_cache_isolation` and `test_diagnostics` (must not log questions, excerpts, credentials, or report keys in `finrag_trace`).

---

## 4. Implementation Order

1. `finrag/intent.py` (G1, G3 normalization)
2. `finrag/research.py` (G2, G3, G4, G5, G6, G7, G8, G9, G10, G13)
3. `finrag/conversation.py` (G9, G11)
4. `finrag/ledger.py` & `finrag/ratios.py` (G12)
5. `finrag/api.py` (G13)
6. New regression tests (`tests/test_gap_closure.py`) + unseen holdout set (`evaluation/gap_closure_holdout.json`)
7. Full verification (pytest, evaluation.run, evaluation.narrative, frontend lint/build, browser_test, isolated ledger verification)
8. Final report (`docs/FINRAG_GAP_CLOSURE_REPORT.md`)
