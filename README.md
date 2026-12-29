# FinRAG

**AI-powered financial research assistant for the Indian paints and coatings industry**

Use [the local workspace](http://127.0.0.1:3000/) to compare annual figures, inspect the inputs behind a ratio and open the exact PDF page behind an answer. FinRAG covers Asian Paints, Berger Paints India, Kansai Nerolac Paints, Indigo Paints, Akzo Nobel India (JSW Dulux in FY2026), Shalimar Paints and Sirca Paints India.

| FY2022–FY2026 | Coverage |
|---|---:|
| Issuers | 7 |
| Approved annual reports | 35 |
| PDF pages | 9,077 |
| Structured rows including comparatives | 3,432 |
| BGE passages | 24,112 |
| Embedding matrices | 35 |

[Official report links and gaps](docs/PAINTS_COMPANY_DATASET.md) · [Implementation report](docs/IMPLEMENTATION_REPORT.md) · [Backup and removal](docs/OLD_DATA_REMOVAL_AND_REBUILD_REPORT.md)

## Research workflow

Choose reports or name issuers and fiscal years explicitly. The default is consolidated. Ask for standalone figures for Indigo FY2022–FY2023. FY2026 denotes the year ended March 2026. Expand methodology for source units, comparative columns and formulas. The evidence panel links to the original PDF.

- Compare revenue growth of all seven companies in FY2026.
- Compare Asian Paints and Berger net profit margin from FY2023 to FY2026.
- What did management disclose about raw material prices?
- Calculate Akzo standalone cash conversion cycle in FY2026.

The app supports historical research. Check the underlying figures and definitions before relying on comparisons. It does not recommend trades or predict returns.

Try “Compare profitability of Asian Paints and Berger over the last three years and explain why”. A follow-up such as “What about their revenue growth?” reuses the previous scope and retrieves new evidence. New chat clears that scope.

[Six engineering phases, benchmarks and operating instructions](docs/RAG_ENGINEERING.md) cover query understanding, optional BM25 and cross-encoder reranking, combined questions, RAGAS page metrics, conversation scope and local operations.

## Architecture

Next.js and React use an authenticated FastAPI SSE endpoint. LangChain loaders, retrievers and LCEL route numeric questions to a per-report JSON ledger and narrative questions to lexical search and BGE-small-en-v1.5 embeddings. Python Decimal computes ratios. Gemini can select exact narrative quotations when configured. Only pinned official PDFs are accepted. Arbitrary uploads are disabled.

[System design](docs/FINRAG_NEW_ARCHITECTURE.md) · [Ingestion](docs/ANNUAL_REPORT_INGESTION.md) · [Extraction](docs/FINANCIAL_DATA_EXTRACTION.md) · [Glossary](docs/PAINTS_DOMAIN_GLOSSARY.md) · [LangChain](docs/LANGCHAIN_IMPLEMENTATION.md) · [Retrieval](docs/RETRIEVAL_ARCHITECTURE.md) · [Formulas](docs/FINANCIAL_CALCULATION_ENGINE.md) · [Citations](docs/CITATION_AND_EXPLAINABILITY.md)

## Installation on Windows

For an existing prepared workspace, keep the installed environment, models and data. Use the launcher only when ports 8000 and 3000 are free. For a fresh checkout use Python 3.12 and Node.js with npm. Run these commands from the repository root in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock
python scripts/download_model.py
python scripts/acquire.py
python -m finrag.paints
python -m finrag.ledger
python -m finrag.paint_index
npm --prefix frontend ci
npm --prefix frontend run build
.\scripts\start.ps1
```

The launcher prompts for the first private account if necessary. Save the issued login key privately. Create additional accounts with `python -m finrag.access username`. Use a single local API worker. Session cookies expire after eight hours or on restart. Keep .env, data/accounts and backup private. Gemini is optional. Set GEMINI_API_KEY and GEMINI_MODEL locally to enable it. Cloud mode sends the question and selected public passages to Google. The local CLI accepts `python -m finrag "Compare revenue growth" --reports asian-2026 berger-2026`.

## Deployment

```powershell
python -m scripts.bundle
```

This writes `dist/finrag`, a self-contained folder of about 93 MB for Render, Railway or Hugging Face Spaces. It runs as one container that needs less than 512 MB of memory. Follow the [deployment guide](docs/FINRAG_DEPLOYMENT_GUIDE.md).

## Verification

```powershell
python -m pytest -q tests
npm --prefix frontend run lint
python -m scripts.browser_test
python -m evaluation.run
python -m evaluation.dense
python -m evaluation.audit_rows
python -m evaluation.coverage
python -m evaluation.narrative
python -m evaluation.replay
```

Browser tests use Chrome, free ports 3108 and 8108, and a test build made with `FINRAG_TEST_BUILD=1`. The checks on 29 December 2026 passed 129 backend and six browser tests.

All 35 reports have a documented exchange disclosure date. Across 20 measures and 68 statement sets, 1,111 of 1,360 results are available. The [calculation guide](docs/FINANCIAL_CALCULATION_ENGINE.md) distinguishes calculated and issuer-reported values.

The [evaluation](docs/INDEPENDENT_EVALUATION.md) records 100 passing API regression cases after a scope fix. Across 28 separate narrative questions, local retrieval passed 26 page-and-detail checks and Gemini mode passed 25. Both passed all seven fresh FY2024 cases. These small sets measure evidence coverage. Independent analyst review remains outstanding.
