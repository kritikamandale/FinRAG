# Phase 1 · FinRAG before changes

Repository inspection covered the Python package, CLI, library scripts, Next application and UI components, tests, evaluation artifacts, package manifests and local data inventory. The workspace started with untracked source files. Generated dependencies, secret values and caches are excluded from review.

## Findings

* All 11 public PDFs have distinct SHA-256 digests matching the corresponding NPZ metadata and library manifest. There are 1,452 pages, 5,780 records, 135 structured tables and 1,707 row records. Exclude the extra plain-text Berkshire index and the fictional sample. Alphabet and Meta have only 2024. Apple, Amazon and NVIDIA have 2024–25. Berkshire alone has 2023–25.
* scripts/library.py skips existing downloads and unchanged indexes. It checks sample text, but a comparative year can match without being the reporting year. The 2024 Berkshire index has a separate legacy path. Publication provenance and error history are incomplete.
* finrag/extract.py uses PyMuPDF text, pdfplumber grids, annual column patterns, page-local prose windows of 350 tokens with roughly 50 overlap and Markdown parents. Repeated headers, mixed units, sparse cells, rotated pages and complex layouts need review. Warnings count detector attempts, not confirmed missing tables. Unmatched lines may remain searchable only as text. All 11 have management discussion markers. Nine contain the literal “notes to consolidated”; nonmatches need variant checks.
* finrag/index.py persists compressed vectors and JSON, constructs an exact FAISS inner product index over normalized BGE ONNX vectors and adds lexical, year and scope adjustments. The encoder does not need replacing. Original prose has kind, page and text. Rows add parent, values, label and caption. Company and report year are catalog fields. No explicit comparative period type or reliable row-level unit protection.
* finrag/answers.py uses a local extractor or Gemini JSON claims with evidence IDs, numeric membership and a year guard. A number appearing somewhere in a record does not establish correct sign, column, currency or reporting entity. No reproducible ratio engine exists.
* finrag/api.py and frontend/app/page.tsx implement a single-report session with SSE, uploads, search, PDF links, and a benchmark view. Page-only citations are ambiguous across reports. Preserve the original CLI, source PDFs, indexes, local default for uploads, design and historical results.
* benchmark.py and tests cover a fixed 20-question Berkshire set, opt-in provider smoke tests, sample parsing, year/scale guards, API and catalog checks. Tuning used those same questions. Results cannot establish expanded accuracy. There is no existing frontend lint task.

## Sequence and architecture decision

Gate additions by issuer, period and extractability. Add versioned source metadata without rewriting original archives. Resolve comparable cells before arithmetic. Reuse dense retrieval for prose and add explicit financial aliases, document-aware citations and section routing. Freeze independently checked questions before live scoring. Then add comparison controls, run regressions and document remaining gaps.

LangChain can standardize loader and retriever interfaces for future alternative providers. It adds dependency churn and would still require custom fiscal period, unit, citation and arithmetic checks. Retain existing components and keep those checks in plain Python.
