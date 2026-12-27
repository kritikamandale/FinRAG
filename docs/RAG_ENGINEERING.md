# FinRAG engineering and validation

## 1. Query understanding

The local planner emits a validated Intent with normalized query, issuer-year IDs, basis, metrics, corrections, clarification and route. It accepts bounded spelling repairs for known financial terms. It never fuzzy-matches company names. Relative periods end at the latest selected fiscal year. Unsupported names, bases and periods remain subject to the existing scope rules. The language coverage is finite. This is a deterministic parser and does not use a remote model to interpret private local questions.

## 2. Retrieval

The original retrieval path combines BGE, phrase signals, domain terms and section preferences. Set FINRAG_RANKING before launching the server or CLI. The default is baseline. The fusion option adds BM25 posting lists over the same filing, reciprocal rank fusion with k=60 over eligible dense, sparse and domain ranks, and a domain-score blend. The neural option reranks up to eight candidates per report with a CPU ONNX cross-encoder using up to 256 tokens per pair. Without weights neural mode falls back to fusion. The model installer verifies both file checksums. No existing embedding files are rewritten.

Run `python scripts/download_reranker.py` to install [MiniLM](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2/tree/a09144355adeed5f58c8ed011d209bf8ee5a1fec). Its small footprint allows it to run alongside BGE. Domain-specific ranking gains have not been established.

## 3. Combined questions

Try “Compare profitability of Asian Paints and Berger over the last three years and explain why”. Explicit numerical and explanatory clauses run separately. The second request uses the resolved report set and reporting basis. Calculations remain local. In cloud mode Gemini only receives the narrative request and retrieved public passages. The combined answer presents calculated values and attributed excerpts separately. It does not assert a causal relationship. Conflicting scopes should be asked separately. This supports a bounded two-step plan, not unrestricted decomposition.

## 4. Evaluation

Run `python -m evaluation.run` for 100 authenticated regression cases and `python -m evaluation.compare` for the 28 paired narrative cases. The latter rotates mode order and warms each mode. The [measured results](../evaluation/ranking_comparison.json) include per-question page ranks, required anchor counts and timings. The questions include development data. They are not an unseen benchmark.

| Mode | All required details | nDCG@3 | MRR | p95 ms |
|---|---:|---:|---:|---:|
| Baseline | 26/28 | .889 | .875 | 283 |
| Fusion | 26/28 | .876 | .857 | 248 |
| Neural | 26/28 | .866 | .845 | 905 |

The default retains the best ranked-page quality in this run. Precision@3 divides by three even with one labelled page. nDCG uses binary relevance over distinct pages. The separate quote_support diagnostic found contiguous normalized passage text in an independent PDFium page read at a mean rate of .667 across questions. It can miss differences in reading order or spread layout. This diagnostic is stricter than the ingestion-text verifier. Neither score establishes claim-level faithfulness. Repeat timing tests on the target machine before estimating throughput.

Install `evaluation/requirements-ragas.txt` in a separate Python 3.12 environment and run `python evaluation/score_ragas.py` there. This uses RAGAS 0.2.15 non-LLM context precision and recall with exact issuer-page IDs. No API key or judge model is needed. Each question has one reference page. With duplicate pages removed, average precision therefore equals reciprocal rank. The [page scores](../evaluation/ragas_pages.json) reproduce recall of 0.928571 in every mode. This is independent metric computation on the same labels. No semantic faithfulness or human relevance grade is implied.

## 5. Conversation scope

The optional POST /api/ask context field contains reports, metrics and basis from the previous response. The API validates the IDs and vocabulary before use. No prior passages, numerical values, user IDs or authentication keys are part of this object. The client keeps the scope with the current analysis and restores it with in-tab history. Starting a new chat, opening a new report or signing out resets the active context. Each turn reruns retrieval. Existing callers can omit context.

Try “Compare Asian Paints and Berger revenue growth”, “What about their profitability?”, “Which one performed better over the previous three years?” and “Explain why”. Highest-value results refer to individual years, not a ranking by multi-year average. Ambiguous requests can require an explicit metric. Context is bounded to the previous turn and does not store a transcript on the server.

## 6. Operations

- The API emits one finrag_trace JSON record per research call in the uvicorn error log. It includes a random trace ID, LCEL stage durations, retrieval route and counts, embedding revision, configured ranking mode, cloud call count, provider token count when available, response outcome and total milliseconds. The record excludes credentials, account names, raw questions, excerpts, embeddings and answers. A configured reranker revision does not imply the model ran for a specific question. Local caches are process-bound and bounded. Financial rows are keyed by filing and verified ledger hash.
- Run `python -m scripts.refresh` for a read-only integrity check. Use `python -m scripts.refresh --apply` offline on a prepared copy to rebuild missing or stale artifacts for approved reports. Back up first, run tests and restart after review. This checks hashes and metadata, not changes to extraction code or accounting definitions. The updater does not discover new issuers. Review and pin new reports separately. Unexpected source or text changes require review.
- Optional container setup uses `docker compose up --build` from a prepared checkout with the local launcher stopped. Account files, approved report artifacts and models mount read-only. Create an account on the host first. The API container runs as UID 10001 and needs read access to those files. Only the UI binds to localhost. Gemini configuration is optional. Neither credentials nor data are built into images. Do not run the container setup concurrently with the native services on port 3000.
- The GitHub Actions workflow runs frontend checks, Python compilation and dataset-independent smoke tests. Manual workflow dispatch adds pinned downloads, incremental ingestion, full backend and 100 API regression checks. There is no deployment job. Remote runs depend on issuer URLs and model availability.

## Test record

| Phase | Local checks |
|---|---|
| Query understanding | 62 backend tests |
| Retrieval | 64 tests including real ONNX inference and 14 development questions in three modes |
| Mixed reasoning | 66 tests including matching results with and without explanation requests |
| Evaluation | 67 tests, 100 API cases, 84 paired retrieval runs and RAGAS page metrics |
| Conversation | 69 tests, production frontend build, lint and six browser tests |
| Operations | 73 tests, 100 API cases, six browser tests and production build. The active data check reported zero pending changes. A temporary Akzo FY2026 rebuild reproduced all 100 rows and skipped work on a second run. |

Docker and remote GitHub Actions were not executed locally. YAML parsing passed. No new live Gemini assessment was performed. Latency measurements are local snapshots and not load tests.
