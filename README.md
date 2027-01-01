# FinRAG

**Backend RAG engine for the annual reports of seven listed Indian paint companies**

FinRAG answers questions about Asian Paints, Berger Paints India, Kansai Nerolac Paints, Indigo Paints, Akzo Nobel India (JSW Dulux in FY2026), Shalimar Paints and Sirca Paints India. Figures come from a ledger of audited statement lines and exact decimal arithmetic. Commentary is quoted from the reports. Every answer cites PDF pages. When the evidence does not support an answer, the engine says so and returns no figure.

Anyone can ask questions on the web page at https://critika-finrag.hf.space. Programs use the API with a key.

| FY2022 to FY2026 | |
|---|---:|
| Companies | 7 |
| Annual reports | 35 |
| PDF pages | 9,077 |
| Statement rows, including comparatives | 3,478 |
| Searchable passages | 24,112 |

## Ask a question

```bash
curl https://YOUR-HOST/api/query \
  -H "X-API-Key: YOUR_KEY" -H "Content-Type: application/json" \
  -d '{"question": "Asian Paints EBITDA growth and revenue change in lakh FY2025"}'
```

The reply holds the answer text, each figure with its unit, formula and cited lines, and a `context` to send with a follow-up such as "What about FY2026?". Swagger documentation is served at `/docs`. See the [API guide](docs/API.md).

What it understands:

| Request | Example |
|---|---|
| Amounts and ratios | Berger current ratio and PAT FY2026 |
| Percentage growth | Asian Paints EBITDA growth FY2025 |
| Absolute change, with a unit | How many lakh did revenue change in FY2025? |
| Margin change in percentage points | Nerolac net profit margin percentage point change FY2026 |
| Comparisons and trends | Compare Asian Paints and Berger revenue from FY2023 to FY2026 |
| Topics | What did management disclose about raw material prices? |
| Open questions | Why did demand for UV LED inks rise at Akzo Nobel in FY2025? |
| Units | Asian Paints revenue FY2026 in billion |
| Follow-ups | Add Berger. Only Berger. Switch to standalone. What about its rupee change? |

Unclear wording gets a question back. "EBITDA change in FY2025" could mean a percentage or an amount, so the engine asks which one. In a list, give every measure its own request, for example "revenue growth and EBITDA amount".

## How it works

```mermaid
flowchart LR
  subgraph Offline["Offline, on your computer"]
    PDF[35 pinned PDFs] --> TXT[Page text] --> LED[Statement ledger]
    TXT --> CH[Passages] --> EMB[BGE embeddings]
  end
  subgraph Online["Online, one process"]
    Q[Question] --> G[Access guard] --> F[Follow-up resolver] --> P[Planner and operations grammar]
    P -->|figures| L[Ledger lookup] --> D[Decimal calculation]
    P -->|commentary| V[FAISS search] --> R[Ranking] --> X[Exact quotations, optionally picked by Gemini]
    P -->|unclear or unsupported| N[Explanation, no figure]
    D --> C[Citation check] --> A[Answer]
    X --> C
  end
  LED -.-> L
  EMB -.-> V
```

| Part | Modules |
|---|---|
| Ingestion | `paints` `ledger` `disclosures` `sectors` `paint_index` |
| Embeddings and vector index | `encoder` (BGE-small ONNX, FAISS) |
| Retrieval and ranking | `research` `ranking` (BM25, rank fusion, ONNX answer check) |
| Question understanding | `intent` `operations` `conversation` `glossary` |
| Financial reasoning | `ratios` |
| Language model | `provider` (Gemini, optional) |
| API, web page and access | `api` `page.html` `access` `filings` `telemetry` |

[Architecture](docs/FINRAG_NEW_ARCHITECTURE.md) · [Calculations](docs/FINANCIAL_CALCULATION_ENGINE.md) · [Retrieval](docs/RETRIEVAL_ARCHITECTURE.md) · [Storage and recovery](docs/STORAGE_AND_RECOVERY.md) · [Reports covered](docs/PAINTS_COMPANY_DATASET.md)

## Install on Windows

Use Python 3.12 from the repository root. The downloads need about 1 GB and the build runs once.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock
python scripts/download_model.py
python scripts/download_reranker.py
python scripts/acquire.py
python -m scripts.refresh --apply
.\scripts\start.ps1
```

The launcher creates the first account and starts the API at http://127.0.0.1:8000/docs. The login key is shown once and is also the API key. Add accounts with `python -m finrag.access username`.

There is a command line too: `python -m finrag "Compare revenue growth" --reports asian-2026 berger-2026`.

## Settings

Copy `.env.example` to `.env`. All settings are optional locally.

| Name | Purpose |
|---|---|
| `FINRAG_ACCOUNTS` | Accounts for a hosted copy, as digests. Create it with `python -m finrag.access --export` |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Let Gemini pick exact quotations when a request sets `cloud`. Figures never use it |
| `FINRAG_CORS_ORIGINS` | Web apps on other sites that may call the API, as exact origins |
| `FINRAG_ALLOWED_HOSTS` | Extra hostnames for a custom domain |
| `FINRAG_RANKING` | `baseline` (default), `fusion` or `neural` |
| `FINRAG_VECTOR_INDEX` | `faiss` (default) or `numpy` |
| `FINRAG_PAGE` | `1` shows the web page at `/`, where visitors ask without a key. The Space switches it on |
| `FINRAG_DOCS` | `0` hides `/docs` and `/openapi.json` |

## Deploy

```powershell
python -m scripts.bundle
```

This writes `dist/finrag`, a 97 MB folder for a Hugging Face Space. It runs on the free ZeroGPU tier as a Gradio Space, without using a GPU. Follow the [deployment guide](docs/FINRAG_DEPLOYMENT_GUIDE.md).

## Test

```powershell
python -m pytest -q tests
python evaluation/accuracy.py
python evaluation/operations.py
python evaluation/verify_operations.py
python -m evaluation.run
```

Results: [financial accuracy](docs/FINANCIAL_ACCURACY_AUDIT.md) · [project audit](docs/FINAL_PROJECT_AUDIT.md) · [measurements and security](docs/BACKEND_AUDIT_AND_REMEDIATION.md) · [cleanup](docs/CLEANUP_AND_STORAGE_REPORT.md)

## Limits

- The engine covers these 35 reports only. It gives no forecasts, share prices or investment advice.
- Growth and changes use the comparative column of one filing. Companies sometimes restate that column, so it can differ from the figure published a year earlier. The answer says so.
- Question parsing is rule based. Unusual wording may be refused.
- Excerpts are real quotations, but they may not cover everything management said.
- An open question is refused when no passage answers it. This is sometimes too cautious, and in rare cases a false premise slips through.
- No qualified financial analyst has reviewed the results.
