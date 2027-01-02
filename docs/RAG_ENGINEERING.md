# FinRAG engineering and validation

## 1. Query understanding

The local planner emits a validated Intent with normalized query, issuer-year IDs, basis, metrics, corrections, clarification and route. It accepts bounded spelling repairs for known financial terms. On this first reading it never guesses company names. A question that gets no figure is read a second time by `finrag/spelling.py`, which also corrects company names and everyday words. Words that the embedding model's dictionary knows stay unchanged, each correction needs one clear candidate, and the answer reports the corrected question in `read_as`. In 558 questions with one random typo, 507 were answered correctly, 50 were refused and one got a text passage. None gave a wrong figure (`python -m evaluation.typos 0 1 2027`).

After a refusal, `finrag/suggest.py` looks for similar questions. It compares the meaning of the question with everyday phrasings of 13 measures and 7 topics, using the BGE model that also searches the passages. It proposes up to three questions and tries each one first. It never answers by itself, because the model can hardly tell profit before tax from profit after tax. It stays silent when a phrasing outside the reports fits best, such as a share price, and for other companies or years.

On the first run with unseen questions, 32 of 42 got a fitting suggestion, and 20 of 22 that the reports cannot answer got none. Phrasings were then added for most of the misses, so the current result of the same sets (60 of 62 and 32 of 32, including the tuning questions) is not an independent measure (`python -m evaluation.suggestions final`). Hindi or Hinglish questions are not understood. Relative periods end at the latest selected fiscal year. Unsupported names, bases and periods remain subject to the existing scope rules. The language coverage is finite. This is a deterministic parser and does not use a remote model to interpret private local questions.

Figures use a closed grammar in `finrag/operations.py`. It gives each metric one operation: level, percentage growth, absolute change or percentage points. An unknown word, a contradiction or an unclear movement stops the figure route with a reason.

## 2. Retrieval

Vectors are searched exhaustively with FAISS in half precision. The index is built from the stored matrix when a report is first read. `FINRAG_VECTOR_INDEX=numpy` uses NumPy with the same results.

The original retrieval path combines BGE, phrase signals, domain terms and section preferences. Set FINRAG_RANKING before launching the server or CLI. The default is baseline. The fusion option adds BM25 posting lists over the same filing, reciprocal rank fusion with k=60 over eligible dense, sparse and domain ranks, and a domain-score blend. The neural option reranks up to eight candidates per report with a CPU ONNX cross-encoder using up to 256 tokens per pair. Without weights neural mode falls back to fusion. The model installer verifies both file checksums. No existing embedding files are rewritten.

Run `python scripts/download_reranker.py` to install the cross-encoder [MiniLM](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2/tree/a09144355adeed5f58c8ed011d209bf8ee5a1fec). By default it only checks whether a passage answers the question. As a ranker it brought no gain.

## 3. Combined questions

Try “Compare profitability of Asian Paints and Berger over the last three years and explain why”. Explicit numerical and explanatory clauses run separately. The second request uses the resolved report set and reporting basis. Calculations remain local. In cloud mode Gemini only receives the narrative request and retrieved public passages. The combined answer presents calculated values and attributed excerpts separately. It does not assert a causal relationship. Conflicting scopes should be asked separately. This supports a bounded two-step plan, not unrestricted decomposition.

## 4. Evaluation

Run `python -m evaluation.run` for 100 authenticated regression cases and `python -m evaluation.compare` for the 28 paired narrative cases. The latter rotates mode order and warms each mode. The [measured results](../evaluation/ranking_comparison.json) include per-question page ranks, required anchor counts and timings. The questions include development data. They are not an unseen benchmark.

| Mode | All required details | nDCG@3 | MRR | p95 ms |
|---|---:|---:|---:|---:|
| Baseline | 27/28 | .938 | .929 | 526 |
| Fusion | 27/28 | .925 | .911 | 586 |
| Neural | 27/28 | .915 | .899 | 1,008 |

The default retains the best ranked-page quality in this run. Precision@3 divides by three even with one labelled page. nDCG uses binary relevance over distinct pages. The separate quote_support diagnostic found contiguous normalized passage text in an independent PDFium page read at a mean rate of .655 across questions. It can miss differences in reading order or spread layout. This diagnostic is stricter than the ingestion-text verifier. Neither score establishes claim-level faithfulness. Repeat timing tests on the target machine before estimating throughput.

## 5. Conversation scope

The optional context field of POST /api/ask and /api/query contains reports, metrics with their operation, unit and basis from the previous response. A fragment such as “What about its rupee change?”, “Add Berger” or “Switch to standalone” is read with the same grammar as a full question, once per earlier metric. A qualifier that cannot be applied leads to a question back. The API validates the IDs and vocabulary before use. No prior passages, numerical values, user IDs or authentication keys are part of this object. The client keeps the scope and sends it back. Each turn reruns retrieval. Existing callers can omit context.

Try “Compare Asian Paints and Berger revenue growth”, “What about their profitability?”, “Which one performed better over the previous three years?” and “Explain why”. Highest-value results refer to individual years, not a ranking by multi-year average. Ambiguous requests can require an explicit metric. Context is bounded to the previous turn and does not store a transcript on the server.

## 6. Operations

- The API emits one finrag_trace JSON record per research call in the uvicorn error log. It includes a random trace ID, LCEL stage durations, retrieval route and counts, embedding revision, configured ranking mode, cloud call count, provider token count when available, response outcome and total milliseconds. The record excludes credentials, account names, raw questions, excerpts, embeddings and answers. A configured reranker revision does not imply the model ran for a specific question. Local caches are process-bound and bounded. Financial rows are keyed by filing and verified ledger hash.
- Run `python -m scripts.refresh` for a read-only integrity check. Use `python -m scripts.refresh --apply` offline on a prepared copy to rebuild missing or stale artifacts for approved reports. Back up first, run tests and restart after review. This checks hashes and metadata. A test compares the stored ledgers with the current parser. The updater does not discover new issuers. Review and pin new reports separately. Unexpected source or text changes require review.
- The GitHub Actions workflow audits the runtime packages, compiles the code and runs the tests that need no data. Manual dispatch adds pinned downloads, ingestion, the full test suite and 100 API regression checks. There is no deployment job.
