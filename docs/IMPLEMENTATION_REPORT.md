# FinRAG rebuild acceptance report

The local build meets the 15 functional criteria below for the approved FY2022–FY2026 reports. The checks cover the available evidence and the tested questions. Incomplete answers and data gaps remain possible.

| # | Criterion | Evidence |
|---:|---|---|
| 1 | Remove old active corpus | [Backup and removal record](OLD_DATA_REMOVAL_AND_REBUILD_REPORT.md). Only the paints registry, ledger and indexes are active. |
| 2 | Build industry corpus | 35 annual reports, 9,077 physical pages and 24,112 passages. [Ingestion](ANNUAL_REPORT_INGESTION.md) |
| 3 | Document issuer coverage | [Seven issuers with five years each](PAINTS_COMPANY_DATASET.md). Indigo FY2022 and FY2023 are standalone only. |
| 4 | Verify source metadata | [35 manifest entries](report_manifest.json) with official URLs, hashes and dates from 19 NSE broadcasts and 16 issuer letters. Dates establish exchange disclosure, not earliest website publication. Titles are standardised. |
| 5 | Provide structured records | [3,432 numeric tokens verified on cited pages](../evaluation/page_audit.json). Token checks cannot validate accounting interpretations. |
| 6 | Rebuild embeddings and indexes | 35 BGE matrices and 35 FAISS indexes. Backend tests compare vector and index contents. |
| 7 | Orchestrate with LangChain | [Loaders, retrievers, LCEL stages and Gemini transport](LANGCHAIN_IMPLEMENTATION.md) exercised through local endpoints and live quote selection. |
| 8 | Separate retrieval paths | [Ledger lookup and hybrid narrative search](RETRIEVAL_ARCHITECTURE.md) tested separately. |
| 9 | Compare periods and peers | [API case results](../evaluation/results.json) include 15 multi-year and 15 cross-company questions. |
| 10 | Trace calculations | [Decimal formulas and definitions](FINANCIAL_CALCULATION_ENGINE.md) with input pages. [Coverage](../evaluation/coverage.json) rose from 975 to 1,111 of 1,360 eligible combinations. |
| 11 | Cite source pages | [Citation design](CITATION_AND_EXPLAINABILITY.md) and [PDFium replay](../evaluation/replay.json) confirming all 27 accepted Gemini quotations. |
| 12 | Abstain on unsupported queries | 10/10 intended abstentions on rerun after a scope correction. Unfamiliar wording can still misroute. |
| 13 | Preserve application functionality | 60 backend and four browser tests passed, including authenticated API use. Frontend lint and production build passed. After restart the homepage returned 200 and both signed-out report endpoints returned 401. |
| 14 | Evaluate independently | [PDF-based evaluation](INDEPENDENT_EVALUATION.md) includes 100 API cases plus 28 narrative questions in each mode. Local passed 26 and Gemini mode passed 25. No external human grading. |
| 15 | Document the implementation | [README](../README.md) links installation, verification, methodology, architecture and limitations. |

Large artifacts and the verified backup remain local. The account was preserved. No commit, push or deployment was made. The PDF anchors and routing rules require review for new reports. The 249 unavailable combinations remain missing. Only one consolidated cash conversion cycle is supported. The seven fresh narrative questions are a small sample. No claim-level factuality estimate or independent causal analysis is implied.
