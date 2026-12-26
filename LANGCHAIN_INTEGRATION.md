# LangChain integration

## Purpose and audit

FinRAG needed a common retrieval interface and a single way to assemble provider prompts while preserving the financial safeguards. Before this change, FastAPI selected reports and directly chose between statement lookup and a hybrid search. Both Gemini routines built JSON prompts inline and called one handwritten REST client. CLI chat used the hybrid reader directly. [Pre-integration audit](evaluation/TECHNICAL_AUDIT.md) and [statement extraction audit](evaluation/FINANCIAL_EXTRACTION_AUDIT.md) describe the earlier stages.

At the integration baseline, 30 public annual PDFs covered 10 companies, 3,470 pages and 13,798 indexed records. These included 292 table parents and 4,227 row records. The parallel extraction layer contained 1,160 normalized cells including comparative columns. The fictional sample and uploads are outside those totals.

## Execution flow

~~~mermaid
flowchart TD
  UI[Next.js report and fiscal year selection] --> API[FastAPI catalog and SSE]
  API --> Scope[LCEL scope validation]
  CLI[CLI ask and chat] --> Scope
  Scope --> Plan[Financial intent and input planning]
  Plan -->|Supported annual intent| Cells[StatementRetriever]
  Cells --> Check[Local verification or Gemini cell selection]
  Check --> Calc[Decimal arithmetic and evidence checks]
  Calc --> Render[Reported figures and calculated context]
  Plan -->|Single report narrative| Hybrid[ReportRetriever]
  Hybrid --> Context[Deduplicated Documents and table parents]
  Context --> Read[Local excerpts or Gemini claims]
  Read --> Verify[Validate claim IDs, numbers and pages]
  Plan -->|Unsupported comparison| Missing[Insufficient evidence]
  Render --> Response[Answer and PDF evidence]
  Verify --> Response
  Missing --> Response
~~~

1. The existing Next.js UI passes one report ID and up to three comparisons to POST /api/ask. The API checks the catalog and resolves only selected archives. Company and FY are scoped before FAISS search. The pipeline also checks each public sidecar against the selected title, filename and filing year. A comparative column can refer to an earlier fiscal year within a filing.
2. [rag_chain.py](finrag/rag_chain.py) uses RunnableLambda and RunnableBranch to scope requests, route by availability of a structured answer, retrieve prose when appropriate and produce the existing answer and sources contract. Missing structured evidence stops the financial path. The CLI uses this chain for answering. Its raw search command still exposes the original rankings.
3. [retrievers.py](finrag/retrievers.py) implements two BaseRetriever classes. StatementRetriever consumes planned document, metric and period keys. Each selected Document includes the printed label, column header, raw value, normalized amount, currency, unit, PDF page, issuer, report FY, source URL, original parent and statement. ReportRetriever wraps the existing semantic and lexical ranking and removes repeated text on the same page. The short E identifiers are local to each report. Document IDs include the source identifier.
4. [finance.py](finrag/finance.py) retains the annual period rules, ambiguity checks, currency and unit constraints, eight calculations and exact cell validation. With cloud enabled the provider must return the expected signed inputs. Python handles arithmetic. The presentation step adds an absolute difference and growth to a same-company consecutive-year revenue pair with consistent units. The two cited reported amounts are the operands. A zero prior revenue suppresses growth.
5. [provider.py](finrag/provider.py) owns the two ChatPromptTemplate definitions and the shared ChatGoogleGenerativeAI client. Change CELL_PROMPT, PASSAGE_PROMPT or TABLE_RULES there. Treat PDF content as data. Only the question and relevant evidence are sent to Gemini. StrOutputParser extracts the JSON text. Each call binds a schema restricting IDs to those retrieved. Local mode requires no model request. Application calls explicitly disable LangSmith tracing.
6. The narrative verifier restricts IDs and numeric tokens, applies period and scale checks, and appends physical PDF pages from trusted records. The existing SSE status, answer and failure messages remain compatible with the Next.js reader. Malformed model output is rejected. Provider exceptions are reduced to safe messages, including a distinct rate-limit message. The evaluation runner retries transient errors with bounded backoff.

## Data and vector compatibility

PyMuPDF and pdfplumber remain in [extract.py](finrag/extract.py). PageSplitter implements LangChain TextSplitter with the existing BGE tokenizer, 350-token page windows and a nominal 50-token overlap. Narrative, notes and management discussion use the same page-local boundary strategy with different section metadata. Tables stay atomic and carry headers on each row. Wide and ambiguous layouts retain the original fallback and warning behavior. Unverified upload metadata remains unknown.

[index.py](finrag/index.py) exposes the existing encoder through Embeddings. Document vectors have no query prefix. Queries retain the BGE retrieval prefix. Normalized float32 vectors remain 384-dimensional, with a 512-token input limit. New documents are embedded in bounded batches. Shape and finite-value checks precede atomic NPZ replacement. Incompatible snapshot versions are rejected. A future model change requires a new version and a separate rebuild.

Public imports skip existing files and verify digests before reuse. Uploads use SHA-256 IDs and their original duplicate guard. New reports get separate archives. No migration, re-embedding or new database is required. The existing normalized vectors, row order, JSON parents and per-document FAISS IndexFlatIP search avoid a conversion to a separate LangChain FAISS docstore. Keeping this adapter preserves the existing reranking and avoids new serialization formats. The original PDF hashes and all 30 index hashes were checked during this integration.

## Dependencies and configuration

Verified with Python 3.12.14. The direct LangChain dependencies are langchain-core 1.9.6, langchain-text-splitters 1.2.0 and langchain-google-genai 4.6.1. The provider installs google-genai 3.12.0. LangSmith is installed transitively and used for the tracing opt-out. The agent framework, community loaders and community FAISS wrapper are unnecessary. See [pinned packages](requirements.lock), [retriever reference](https://reference.langchain.com/python/langchain-core/retrievers/BaseRetriever) and [Gemini integration](https://docs.langchain.com/oss/python/integrations/chat/google_generative_ai).

Run from the project root in PowerShell. For a clean checkout follow the [model and public filing setup](README.md) as well. Existing installations should retain the current data and models.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.lock
& $py -m pip check
& $py -m uvicorn finrag.api:app --host 127.0.0.1 --port 8000
~~~

In another terminal run the following for frontend development, or use scripts/start.ps1 instead of both commands when the frontend is already built and the ports are free.

~~~powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- -H 127.0.0.1
~~~

Open [FinRAG](http://127.0.0.1:3000). Keep GEMINI_API_KEY and GEMINI_MODEL in the root .env. No new key is required. The benchmark used gemini-3.1-flash-lite. The client explicitly selects the Gemini Developer API, leaves temperature at the provider default as before and requests JSON with a 60-second timeout. Connections close after requests to avoid stale sessions. Retry from the UI or switch to Local if the provider is unavailable.

## Verification

~~~powershell
& $py -m pytest -q
& $py -m scripts.evaluate --integration
# Optional network calls consume configured Gemini quota.
$env:FINRAG_LIVE = "1"
& $py -m pytest -q
& $py -m scripts.evaluate --integration --live
& $py -m scripts.compare_integration
~~~

Use --resume with the same live command after interruption. Run npm.cmd run lint and npm.cmd run e2e inside frontend with the servers running and Chrome available. The two browser checks cover desktop and mobile. The [original benchmark](evaluation/RAG_EVALUATION_REPORT.md) and [historical Berkshire suite](evaluation/README.md) remain separate.

The original offline test suite passed 36 tests with four live checks skipped. The integrated suite passed 45 tests with the four live checks enabled. Five new tests cover document metadata, embeddings and splitter behavior, safe failures, snapshot preservation and full-chain case replay. The existing HTTP mock was moved to the chat-model boundary. Ruff E4/E7/E9/F, pip check, frontend ESLint, TypeScript and both Playwright tests passed.

The financial runner matched 50/50 locally before and after integration. One in-memory run of all 50 cases including scoring took about 7.8 ms before, compared with 46.3 ms on the first integrated run and 15.0 ms on a repeat. This is a small single-machine observation with reports preloaded. It excludes API, network and PDF loading. The added object creation and orchestration cost time. No speedup is claimed.

The [matched comparison](evaluation/LANGCHAIN_COMPARISON.md) found no scoring change. The [fresh Gemini run](evaluation/langchain-gemini.json) matched 45/45 answerable references and abstained on 5/5 unsupported requests. It retained the same ranked candidates and scored answer text as the saved Gemini run. The [local run](evaluation/langchain-local.json) also matched. The runner compares fingerprints over the case, model name and source facts. It checks selected signed cells and deterministic calculations before UI-only comparison context. Network timeouts and HTTP 503/504 errors required retries and resumption. All 50 cases completed. The live run provides no evidence for a latency improvement.

As an additional retrieval check, all 20 historical Berkshire 2024 questions produced the same ordered evidence IDs, page numbers and excerpt text as their saved final-run records. This check compares retrieval only. The four separate live smoke tests check actual generation.

## Limitations

Document selection is explicit. The structured benchmark covers supported annual metrics with preselected reports. The narrative path still depends on lexical and semantic ranking. The original unstructured total-assets smoke check remains 29/30. The structured route reconciles the unlabeled Berkshire 2023 balance sheet. Text matching alone cannot independently prove every narrative claim. Arbitrary cross-document explanations, currency conversion, OCR and automatic share-split adjustments remain outside scope. An independent held-out evaluation is still needed for unfamiliar wording, prose and ambiguous notes.
