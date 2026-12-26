# Adaptive retrieval architecture

The [read-only audit](ADAPTIVE_AUDIT.md) records the starting point. The current public library has 30 annual reports, 10 companies, 3,470 pages and 13,798 searchable records. All 30 index hashes were checked. No migration is required.

~~~mermaid
flowchart TD
  UI[Company and FY selectors] --> Scope[Resolve permitted filings]
  Scope --> Query[Parse original question]
  Query -->|Ambiguous or incompatible| Stop[Request clarification or abstain]
  Query -->|Annual figures| Plan[Expand formula inputs by filing and FY]
  Plan --> Cells[Validate complete unique statement cells]
  Cells -->|Missing or conflicting| Stop
  Cells --> Calc[Decimal arithmetic and validation]
  Calc -->|Optional| Model[Gemini checks cell IDs and signed amounts]
  Calc --> Render[Render verified evidence]
  Model --> Render
  Query -->|Explanation| Search[FAISS and page sentence search]
  Search --> Context[Rank by clause and remove overlapping text]
  Context -->|Optional| Select[Gemini selects passage ID and page]
  Context --> Render
  Select --> Render
  Render --> SSE[API answer and linked evidence]
~~~

The existing FastAPI SSE endpoint and CLI call the LCEL chain in finrag/rag_chain.py. The catalog controls the selection. The query parser cannot open arbitrary reports. The original upload and demo readers remain available without audited metadata. Public financial requests cannot fall back to unverified prose if a numerical input is missing.

The original ReportRetriever remains available for direct hybrid retrieval. Public narrative queries combine BGE and FAISS with a lazy in-memory sentence index on the cached Report. It stores references to text records, term frequencies and adjacent word pairs. The reader scores weighted term coverage, ordered pairs, existing search scores, section hints and the subject of causal clauses. No embeddings are trained or rewritten. The initial request may pay a cache construction cost. Search stops at the configured ranking depth and returns shorter excerpts to the answer step. Independent clauses can each contribute evidence. Related follow-ups keep their subject. Page-local passages retain the parent record ID. Gemini selects passages using a supplied ID and physical page. Only server-held text is rendered. A missing clause, invented page or empty selection yields insufficient evidence.

The UI keeps the existing visual design. The evidence panel displays record identifiers and distinguishes comparative fiscal columns from report years. Calculations display formulas and underlying reported cells. Click a citation to open its physical PDF page.

## Reproduction

Run these commands at the repository root using the existing virtual environment and local report library. The two live benchmark commands and live smoke tests consume configured Gemini quota. Use --resume only after an interruption with unchanged cases and code.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m scripts.adaptive_eval
& $py -m scripts.adaptive_eval --live
& $py -m scripts.narrative_gold
& $py -m scripts.narrative_eval
& $py -m scripts.narrative_eval --live
& $py -m scripts.adaptive_report
& $py -m pytest -q
$env:FINRAG_LIVE = "1"
& $py -m pytest -q tests/test_berkshire_live.py
~~~

Run npm.cmd run lint and npm.cmd run build in frontend. With the local servers running, npm.cmd run e2e verifies desktop and mobile. No additional packages or credentials are needed. The [financial results](ADAPTIVE_RETRIEVAL_BENCHMARK.md) and [narrative results](NARRATIVE_RETRIEVAL_EVALUATION.md) use separate references and metrics. Earlier traces and the retrieval experiment remain historical artifacts.

## Boundaries

The final integrity check matched all 30 PDF and index digests. The offline suite passed 60 tests and skipped four opt-in cloud tests. The live-enabled run passed 62 of 64 tests on the first attempt. Two original Berkshire provider calls failed with transport errors and both passed when retried. Three browser tests passed, including formula inputs and narrative PDF links. The Next.js production build, frontend lint and Python Ruff checks passed.

Multi-report numerical reasoning requires explicit report selections. Cross-report free-form synthesis remains unsupported. Metadata cannot resolve every name or a report outside the library. The narrative reader is extractive. A sourced sentence can be incomplete or miss the intended causal relationship. The controlled tests are curated and were used during development. Investigate held-out multi-company reports, novel wording and ambiguous operating periods before generalizing these results.
