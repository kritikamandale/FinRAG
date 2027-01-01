# FinRAG architecture

One Python process serves the API and holds everything it needs. There is no database, queue or second service.

## A request

```mermaid
sequenceDiagram
  participant C as Client
  participant G as Access guard
  participant R as Follow-up resolver
  participant P as Planner
  participant E as Evidence
  participant M as Gemini (optional)
  C->>G: question, key, context
  G->>G: key, size, rate and slot checks
  G->>R: accepted request
  R->>P: full question and reports
  P->>P: company, year, basis, metric, operation, unit
  alt figures
    P->>E: ledger rows for report and basis
    E-->>P: rows, checked against pinned hashes
    P->>P: Decimal calculation
  else commentary
    P->>E: vector search and ranking per report
    E-->>P: passages
    opt cloud requested
      P->>M: question and passages
      M-->>P: quotations, checked word for word
    end
  else unclear or unsupported
    P-->>C: explanation without figures
  end
  P->>P: every cited text must be on its page
  P-->>C: answer, figures, citations, context
```

## Modules

| Concern | Module | Notes |
|---|---|---|
| Report register and page text | `paints` | Only pinned PDFs are read. Reads and hashes also work on packed files |
| Statement rows | `ledger`, `disclosures` | Current and comparative columns with page, basis and unit |
| Passages | `paint_index`, `sectors` | Split by page and section, never across pages |
| Embeddings and vector index | `encoder` | BGE-small-en-v1.5 on ONNX Runtime. FAISS exhaustive search in half precision, or NumPy |
| Ranking | `ranking` | Default blend or BM25 with rank fusion. An ONNX cross-encoder checks whether a passage answers the question |
| Wording to figures | `operations` | Closed grammar. No arithmetic and no data access |
| Pipeline | `research` | Plan, retrieve, validate, compute, write, verify |
| Follow-ups | `conversation` | Applies a fragment to the previous scope, which the client holds |
| Formulas | `ratios` | Decimal arithmetic, one filing and basis per result |
| Language model | `provider` | The only module that calls Gemini. Timeout, retries, safe errors |
| HTTP | `api`, `access` | Validation, keys, sessions, limits, headers |
| Report PDFs on a slim host | `filings` | Downloads from the official link and checks the hash |

## On Hugging Face

```mermaid
flowchart LR
  C[Your program] -->|"X-API-Key"| H["name-finrag.hf.space"]
  subgraph Space["Gradio Space on ZeroGPU, free"]
    H --> A["space/app.py"]
    A --> F["FastAPI app: /api, /docs, /health, /ready"]
    A -.->|key needed| G["Gradio page, no functions"]
    F --> E[FinRAG engine on the CPU]
  end
  S[Space secrets] -.-> F
```

`space/app.py` is a small adapter. It imports the same app that runs locally, so there is one API and one set of tests. Gradio is there because the free tier requires it.

## Design choices

- **Figures never come from a language model.** Gemini can only choose a quotation, and a quotation that is not word for word in the passage is dropped.
- **Every metric gets exactly one operation**: level, percentage growth, absolute change or percentage points. A word the grammar does not know stops the figure route.
- **The vector index is built when a report is first read.** One report has under 1,500 vectors, so this takes a few milliseconds. An index file would only store the same vectors twice.
- **A passage must answer the question, not just share its words.** "Why did the company acquire a cement plant?" is refused, although the report mentions acquisitions, cement and plants.
- **Endpoints are ordinary functions that run in a thread pool.** The work is CPU-bound, so async code would block the event loop. Six answers can run at once.
- **One worker.** Sessions and limits live in its memory.
