# Implementation summary

## Outcome

The 11 original annual reports and original benchmark remain intact. The app now serves 30 public filings, with 19 additions covering earlier years and four new issuers. The approved additions include Coca-Cola, Costco Wholesale, Tesla and Walmart. The library grew from 5,780 to 13,798 searchable records. The app can compare up to four public reports, compute eight financial measures and display supporting cells with document-qualified page links.

## Files and responsibilities

Area | Changes
---|---
Source intake | scripts/candidates.json, approved.json, screen.py, pages.py, expand.py and enrich.py implement review, staging, indexing, metadata and status records.
PDF and index | finrag/extract.py and index.py extend parsing and attach metadata without rewriting the original vectors. finrag/statements.py records annual cells and diagnostics.
Answers | finrag/finance.py resolves fiscal columns and calculates. finrag/answers.py shares the provider transport and rejects embedded claim citations. finrag/api.py exposes the expanded catalog, comparison scope and evidence over SSE.
Evaluation | scripts/gold.py, evaluate.py, results.py and coverage.py create or check questions.json, local.json, gemini.json, expanded-library.json and the Markdown reports here.
Frontend | frontend/app/page.tsx and globals.css add selectors and evidence links. Package files, eslint.config.mjs, playwright.config.ts and e2e/workspace.spec.ts add development checks.
Tests and operations | tests/test_finance.py and test_evaluation.py cover the structured path and replay. The project README describes ingestion, evaluation and local startup.

## Verification

* All 30 PDF hashes match distinct snapshots and metadata. Repeating the incremental import found no missing indexes. The original semantic reader reproduced the FY asset lookup on 29 of 30. The structured path also resolves the unlabeled Berkshire 2023 total.
* The live-enabled Python run passed 40 tests, including four historical Gemini smoke tests. The final offline replay passed 36 tests and skipped those four network tests as designed. Both saved candidate sets and final outputs are checked against the financial route. Ruff passed the E4, E7, E9 and F checks.
* Next.js production build, TypeScript and ESLint passed. Two headless Chrome tests passed against the local production app, covering desktop comparison and mobile selection. The local catalog returned 30 public reports plus the sample.
* Gemini and local mode matched all 50 references, including 45 answerable cases and five abstentions. Two transient provider errors were retried. The affected Berkshire case was refreshed after reconciliation. The [evaluation report](RAG_EVALUATION_REPORT.md) includes company, year and category breakdowns. The [historical baseline](README.md) remains separate.

## Boundaries and next steps

The evaluation uses selected documents, known metrics and a curated set. The model selects signed source cells and Python renders the final numbers. No general accuracy guarantee follows from this run. The highest-value next test is a held-out set with unfamiliar paraphrases, segment and parent-only questions, prose, footnotes, mixed fiscal calendars and cases requiring document discovery. Independently review source rows for those cases before testing.

The current library is USD-only. Publication dates are unverified, although period end, source URL, PDF creation metadata and hashes are recorded. Table continuations without their own columns, OCR, share-class adjustments and complex debt definitions require review. Prioritize [missing statement inputs](DATASET_AUDIT.md) and the [extraction flags](expanded-library.json) before adding more filings. Local data remains outside version control. No commit, push or deployment was made.
