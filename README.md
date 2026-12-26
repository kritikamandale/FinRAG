# FinRAG

**Controlled local pilot only.** The [latest regression run](evaluation/PHASE9_COMPARISON.md) scored 80/80 Local and 76/80 with Gemini, including four provider failures. Both modes passed all six previously missed narrative cases. The questions informed development. Verify answers against the filings and test fresh reports before broader use. See [Phase 8](evaluation/PHASE8_COMPARISON.md) for deployment restrictions.

The backend now runs a [LangChain retrieval pipeline](LANGCHAIN_INTEGRATION.md) with separate financial and narrative paths. For an existing checkout, install the updated requirements.lock in the project virtual environment and restart FastAPI. Keep the current models, PDFs, vector archives and metadata in place. The evidence panel now shows record IDs and comparative periods. The existing environment variables still apply.

See [adaptive architecture](evaluation/ADAPTIVE_RETRIEVAL_ARCHITECTURE.md), [query parsing](evaluation/QUERY_UNDERSTANDING.md), [context filtering](evaluation/FINANCIAL_CONTEXT_FILTERING.md), [financial results](evaluation/ADAPTIVE_RETRIEVAL_BENCHMARK.md) and [narrative results](evaluation/NARRATIVE_RETRIEVAL_EVALUATION.md).

## Public report library

The [active catalog](evaluation/DATASET_AUDIT.md) has **10 companies, 30 reports and 13,798 searchable records**. Use the company and fiscal year selectors or search the sidebar. Add up to three public reports with **Compare report**. Each citation opens its own PDF at the physical page. The sample and uploads are excluded from the public counts.

Try Apple FY2025 with "Calculate free cash flow." Add Apple FY2024 for "Compare revenue" or "Calculate revenue growth." Choose Walmart and Costco FY2025 for "Which had higher operating income and by how much?" Use one report at a time for explanations. Cloud mode sends the question and candidate evidence to Gemini. Local mode performs the same supported arithmetic without sending data.

For a fresh installation, first follow the Python and Berkshire 2024 setup below. Keep [the original ten URLs](scripts/reports.json) and [reviewed additions](scripts/approved.json) separate. Run from the repository root.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m scripts.library --download
& $py -m scripts.library
& $py -m scripts.verify_library
& $py -m scripts.screen
& $py -m scripts.pages
& $py -m scripts.expand
& $py -m scripts.enrich
& $py -m scripts.coverage
```

The first three commands cover the original collection. The remaining steps stage the approved additions, inspect pages, index missing reports, refresh metadata and check the active catalog. Existing PDF files and vector indexes are reused. Do not delete the local data directory. Review extraction warnings before approving a new source. Reload the workspace after ingestion.

## Development benchmarks

```powershell
& $py -m scripts.adaptive_eval
& $py -m scripts.narrative_eval
& $py -m pytest -q
# Optional provider runs
& $py -m scripts.adaptive_eval --live
& $py -m scripts.narrative_eval --live
& $py -m scripts.adaptive_report
```

Live runs use Gemini quota. Use --resume only after an interruption with the same cases and code. The report generator checks the original reference fingerprints and replays stored financial selections offline. The [original expanded assessment](evaluation/RAG_EVALUATION_REPORT.md), [LangChain comparison](evaluation/LANGCHAIN_COMPARISON.md) and [retrieval experiment](evaluation/retrieval-audit/README.md) record earlier versions. Keep those historical artifacts separate. The Benchmarks screen preserves the original Berkshire comparison.

## Local web workspace

Open [FinRAG](http://127.0.0.1:3000) and [FastAPI documentation](http://127.0.0.1:8000/docs). The Windows launcher starts both processes in the background on loopback only. After an update stop the old local processes, rebuild the web client and launch from a private PowerShell terminal. The launcher asks for the first username and prints its login key once. Keep that key private.

```powershell
npm.cmd --prefix frontend run build
.\scripts\start.ps1
```

For a fresh checkout, follow the Python setup below first. Run the demo to create its index. Download and index the Berkshire PDF as described below to enable that report. Install Node.js 22 and run these commands to build the production interface.

```powershell
Set-Location frontend
npm ci
npm run build
Set-Location ..
.\scripts\start.ps1
```

For foreground development, run `.\.venv\Scripts\python.exe -m uvicorn finrag.api:app --host 127.0.0.1 --port 8000` and `npm run dev -- -H 127.0.0.1` in separate terminals, the latter from frontend. Stop any existing servers on those ports first.

The UI uses Next.js, React, TypeScript, Tailwind and a local shadcn/ui button. The Next.js server proxies /api to FastAPI. GET /api/reports lists documents, POST /api/reports indexes a PDF, GET /api/reports/{key}/pdf serves the source and GET /api/benchmark returns historical comparisons. POST /api/ask streams status events and normally emits an answer or failure via SSE. A missing snapshot can interrupt the stream. POST requests require the X-Finrag header set to 1. This marker provides no user authentication.

The API requires a session. Issue additional accounts with `.\.venv\Scripts\python.exe -m finrag.access username`. Each username belongs to one owner. Do not reassign a name to a different owner. Keep the 8-hour session cookie private. The sign-in form posts username and key to /api/session. Sign out to invalidate that session. The server keeps key digests under data/accounts and separate upload directories under data/uploads. Pre-update uploads remain unassigned. Re-upload only authorized documents. Keep the local data directory private and backed up.

Use one process bound to loopback. Do not expose this service publicly. Cloud mode sends questions and relevant public filing evidence to Google. The server blocks Gemini requests for uploads and the demo. This HTTP policy does not govern the standalone CLI. Before a shared release, review [security and remaining gates](evaluation/PHASE8_COMPARISON.md), including worker isolation, TLS and FINRAG_SECURE_COOKIE=1 for HTTPS.

To verify the login flow on separate local ports, set $env:FINRAG_TEST_BUILD="1" for an isolated frontend build, then run the project Python with -m evaluation.independent.phase8.browser from the repository root. The test creates a temporary account and cleans up its servers and files. Unset FINRAG_TEST_BUILD for normal builds.

See the [updated evaluation](evaluation/README.md) and [side-by-side results](evaluation/v2.csv).

A terminal tool for one digital financial PDF per index. The sample uses fictional Northstar Tools figures. Its actual PDF pages are 1 and 2.

## Run from PowerShell

The existing workspace has a virtual environment, BGE model and demo snapshot. No activation is required.

```powershell
.\.venv\Scripts\python.exe -m finrag demo
.\.venv\Scripts\python.exe -m finrag chat --store data/demo.npz
```

Try "What was revenue in FY 2025?", "Net profit in 2024?" or "Why did sales grow?" Enter /quit to leave.

## Your report

Put a digital PDF at data/report.pdf or pass another path. Index replaces the selected snapshot. Use a different --store for each report you want to retain.

```powershell
.\.venv\Scripts\python.exe -m finrag index data/report.pdf
.\.venv\Scripts\python.exe -m finrag search "Revenue" -k 5
.\.venv\Scripts\python.exe -m finrag ask "Revenue in FY 2025?"
.\.venv\Scripts\python.exe -m finrag chat
```

Compare plain text retrieval with the same encoder using a separate snapshot.

```powershell
.\.venv\Scripts\python.exe -m finrag index data/report.pdf --baseline --store data/plain.npz
.\.venv\Scripts\python.exe -m finrag search "Revenue" --store data/plain.npz
```

## Optional Gemini generation

Copy .env.example to .env. Set GEMINI_API_KEY and GEMINI_MODEL to a key and a supported Gemini model ID from your account. Keep the key local. Only --gemini sends the question and selected evidence to Google and may incur API charges. Use public reports or documents approved for that provider.

```powershell
.\.venv\Scripts\python.exe -m finrag chat --gemini
```

Default local mode uses exact row labels and quotes matching text. Use search to inspect semantic matches for paraphrases. Local answers are extractive and do not use an LLM. Gemini checks IDs and numeric tokens but cannot guarantee accurate year, sign, unit or inference. Verify the original PDF.

## Fresh install on Windows with Python 3.12

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe scripts/download_model.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m finrag demo
```

The local environment here uses the installed Codex Python runtime. Recreate it if that runtime path changes. The lock file targets 64-bit Windows. scripts/download_model.py fetches pinned, checksum-verified [BGE ONNX weights](https://huggingface.co/Xenova/bge-small-en-v1.5) and tokenizer. scripts/make_sample.py recreates the example PDF.

## Layout and limits

- finrag/extract.py reads prose with PyMuPDF, detects ruled tables with pdfplumber and links labeled rows to parent tables.
- finrag/index.py runs local ONNX embeddings and exact cosine search. Each .npz holds normalized vectors, original passages and metadata. FAISS loads the vectors in memory. Protect snapshots as you would the original reports.
- finrag/answers.py handles local extracts, Gemini requests and evidence validation.
- finrag/__main__.py provides demo, index, search, ask and chat.
- tests/ uses the example PDF and a mocked Gemini response. No live provider is needed.

Designed for selectable English text, simple ruled tables and borderless annual statements with a single year header and explicit scale. Merged, rotated, multi-page or scanned layouts need manual checking. No OCR, financial forecasting or autonomous calculations. A missing match means only that the supplied evidence was insufficient.

## Berkshire Hathaway live example

The workspace includes the locally indexed [2024 report](https://www.berkshirehathaway.com/2024ar/2024ar.pdf). For a fresh checkout, save it as data/berkshire-2024.pdf and run the index command below once. To use the existing snapshot, start with the chat command. These Gemini requests consume API quota.

```powershell
.\.venv\Scripts\python.exe -m finrag index data/berkshire-2024.pdf --store data/berkshire.npz
.\.venv\Scripts\python.exe -m finrag chat --store data/berkshire.npz --gemini
```

Try “What were Berkshire Hathaway total revenues in 2024?” Check PDF page 90. The opt-in live tests check the two financial figures, a BNSF disclosure and an unsupported future question. They use the exact PDF snapshot identified by its file hash. Generated wording and pages can vary.

```powershell
$env:FINRAG_LIVE = '1'
.\.venv\Scripts\python.exe -m pytest tests/test_berkshire_live.py -q -s
Remove-Item Env:FINRAG_LIVE
```
#   F i n R A G  
 