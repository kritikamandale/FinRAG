# FinRAG

**A financial question-answering system that reads the annual reports of seven listed Indian paint companies and cites the page behind every answer.**

[![Checks](https://github.com/kritikamandale/FinRAG/actions/workflows/finrag.yml/badge.svg?branch=main)](https://github.com/kritikamandale/FinRAG/actions/workflows/finrag.yml)
[![Live app](https://img.shields.io/badge/live_app-Hugging_Face-ffcc4d)](https://critika-finrag.hf.space)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776ab)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)

| Public link | Address |
|---|---|
| **Live app**, no account needed | **https://critika-finrag.hf.space** |
| Hugging Face Space | https://huggingface.co/spaces/Critika/finrag |
| API documentation | https://critika-finrag.hf.space/docs |

![FinRAG home page with example questions and pick lists](docs/images/home.png)

## Contents

1. [About the project](#about-the-project)
2. [Features](#features)
3. [Using the app](#using-the-app)
4. [Example questions](#example-questions)
5. [Reports and measures covered](#reports-and-measures-covered)
6. [How the RAG works](#how-the-rag-works)
7. [Architecture](#architecture)
8. [Technology](#technology)
9. [Accuracy](#accuracy)
10. [API](#api)
11. [Run it locally](#run-it-locally)
12. [Settings](#settings)
13. [Project structure](#project-structure)
14. [Tests and evaluation](#tests-and-evaluation)
15. [Deployment](#deployment)
16. [Security and privacy](#security-and-privacy)
17. [Limitations](#limitations)
18. [Troubleshooting](#troubleshooting)
19. [Documentation](#documentation)
20. [Author and licence](#author-and-licence)

## About the project

**The problem.** An annual report can have several hundred pages. The same figure appears for the parent company and for the whole group, for this year and for the previous one. A general chatbot can mix these up or invent a number, and it is hard to check where its answer came from.

**The solution.** FinRAG uses retrieval-augmented generation (RAG): it first finds the evidence in the reports and then builds the answer only from that evidence. Three rules apply to every answer:

1. **A language model never writes a figure.** Figures come from statement lines extracted from the reports, and code calculates with them exactly.
2. **Every answer names its source.** Figures and quotations link to the page in the official PDF.
3. **No evidence, no answer.** FinRAG says what it could not find instead of guessing.

**Who it is for.** Students, analysts and anyone who wants to look up or compare these companies without searching through the PDFs, and developers who want to study a RAG system whose answers can be checked.

## Features

| Feature | What it does |
|---|---|
| **Exact figures** | Looks up amounts and calculates ratios, margins, growth and changes |
| **Comparisons and trends** | Compares companies over up to five years and ranks them |
| **Management commentary** | Finds what a report says about topics such as demand, risks or raw material prices, and quotes it |
| **Page citations** | Opens the official PDF at the cited page |
| **Group or parent company** | Keeps consolidated and standalone figures apart. Consolidated is the default |
| **Follow-up questions** | Understands "What about Berger?" after an earlier question |
| **Typing mistakes** | Corrects small mistakes and shows how it read the question when that changed the answer |
| **"Did you mean" suggestions** | Offers similar questions that it can answer after a refusal |
| **Conversation history** | Lets you reopen and continue the conversations of this visit |
| **Web page and API** | One page for people, and a documented JSON API for programs |
| **Runs without paid services** | The models run on a normal CPU. Gemini is optional |

## Using the app

Open **https://critika-finrag.hf.space**.

1. Type a question, click an example, or choose a company, a topic and a year from the lists.
2. Read the answer. Click a page number to open that page of the report.
3. Ask a follow-up, or click **New conversation** to start again.
4. Click **History** to return to an earlier conversation. History is deleted when you refresh or close the page.

![Revenue of Asian Paints and Berger Paints over five years, with a page link for every figure](docs/images/answer.png)

The app goes to sleep after 48 hours without visitors. The next visit then has to wait for it to start.

## Example questions

| Kind | Example |
|---|---|
| Amount or ratio | Berger current ratio and profit after tax FY2026 |
| Growth | Asian Paints EBITDA growth FY2025 |
| Change in rupees | How many lakh did Asian Paints revenue change in FY2025? |
| Change in a margin | Nerolac net profit margin percentage point change FY2026 |
| Comparison or trend | Compare Asian Paints and Berger revenue from FY2023 to FY2026 |
| Ranking | Which company had the highest revenue in FY2026? |
| Parent company only | Indigo Paints standalone revenue FY2026 |
| Commentary | What did Berger say about raw material prices in FY2026? |
| Follow-up, one at a time | "What about FY2025?", then "Add Berger", then "Switch to standalone" |

Name the company, the year and the measure for the best results. FY2026 means the year that ended in March 2026.

## Reports and measures covered

All 35 reports are official annual reports for FY2022 to FY2026, five for each company:

- Asian Paints
- Berger Paints India
- Kansai Nerolac Paints
- Indigo Paints (standalone figures only for FY2022 and FY2023)
- Akzo Nobel India (named JSW Dulux in the FY2026 report)
- Shalimar Paints
- Sirca Paints India

| Data | Count |
|---|---:|
| PDF pages | 9,077 |
| Statement rows, including prior-year columns | 3,478 |
| Searchable passages | 24,112 |

| Group | Measures |
|---|---|
| Statement amounts | Revenue, profit before and after tax, assets, equity, cash, inventory, receivables, employee expenses, operating cash flow and more |
| Profitability | EBIT, EBITDA, gross margin, EBIT margin, EBITDA margin, net profit margin, ROE, ROCE |
| Liquidity and debt | Current ratio, quick ratio, working capital, debt to equity |
| Efficiency and cash | Inventory, receivables and payables turnover, cash conversion cycle, free cash flow |

Some measures are missing for some companies, because their reports do not disclose the inputs. See the [list of reports](docs/PAINTS_COMPANY_DATASET.md) and the [formulas](docs/FINANCIAL_CALCULATION_ENGINE.md).

## How the RAG works

FinRAG sends each question down one of two routes, because figures and text need different treatment.

| RAG step | Questions about figures | Questions about commentary |
|---|---|---|
| **Retrieve** | Looks up the statement lines for the company, year and basis | Searches the passages by meaning and by words |
| **Check** | Compares the data with its stored checksum | A small model rejects passages that do not answer the question |
| **Generate** | Calculates with exact decimals and writes the result into a fixed format | Quotes the passage. If an API request allows it, Gemini selects the sentences |
| **Verify** | Confirms that the cited line is on the cited page | Confirms that the quotation is word for word on the cited page |

### Worked example

"Asian Paints EBITDA growth FY2025" needs three lines from page 223 of the report, in ₹ crore:

| Line | FY2025 | FY2024 |
|---|---:|---:|
| Profit before tax | 5,103.07 | 7,347.77 |
| + Finance costs | 227.02 | 205.17 |
| + Depreciation and amortisation | 1,026.34 | 853.00 |
| **= EBITDA** | **6,356.43** | **8,405.94** |

Growth = 100 × (6,356.43 / 8,405.94 − 1) = **−24.38 %**. The answer shows the formula and links to the page.

## Architecture

One Python process serves the web page, the API and the engine. There is no database and no second service.

```mermaid
flowchart TB
  subgraph Offline["1. Prepared once, offline"]
    PDF["35 official PDFs"] --> TXT["Text of every page"]
    TXT --> LED[("Statement ledger")]
    TXT --> EMB[("Passages and embeddings")]
  end

  subgraph Online["2. For each question"]
    U["Web page or API client"] --> G["Access check and limits"]
    G --> Q["Understand the question"]
    Q -->|Figure| L["Look up statement lines"]
    L --> D["Exact calculation"]
    Q -->|Commentary| S["Search and rank passages"]
    S --> C["Does the passage answer it?"]
    C -.->|"optional, API only"| M["Gemini selects sentences"]
    Q -->|"Unclear or unsupported"| N["Explain and suggest questions"]
    D --> V["Verify citations"]
    C --> V
    M --> V
    V --> A["Answer with page links"]
  end

  LED -.-> L
  EMB -.-> S
```

| Part | What it does | Code in `finrag/` |
|---|---|---|
| Ingestion | Reads the PDFs, extracts statement lines and splits the text into passages | `paints` `ledger` `disclosures` `sectors` `paint_index` |
| Understanding | Recognises companies, years, measures, units and follow-ups with fixed rules | `intent` `operations` `conversation` `spelling` `glossary` |
| Calculation | Computes ratios, growth and changes | `ratios` |
| Search and ranking | Combines similarity of meaning with word matches, then checks the passage | `encoder` `research` `ranking` |
| Suggestions | Finds similar questions after a refusal | `suggest` |
| Optional language model | The only part that contacts Gemini | `provider` |
| Service | API, web page, sign-in, limits and report links | `api` `page.html` `access` `filings` `telemetry` |

More detail: [architecture](docs/FINRAG_NEW_ARCHITECTURE.md), [RAG engineering](docs/RAG_ENGINEERING.md) and [retrieval](docs/RETRIEVAL_ARCHITECTURE.md).

## Technology

| Area | Technology | Used for |
|---|---|---|
| Language | Python 3.12 | The whole backend |
| API | FastAPI, Pydantic, Uvicorn | Endpoints, validation and the server |
| Web page | HTML, CSS and JavaScript in one file | The interface, without a framework |
| RAG pipeline | LangChain Core and text splitters | The chain of steps, documents and passages |
| Embeddings | BGE-small-en-v1.5 on ONNX Runtime | Turning text into 384 numbers that represent its meaning |
| Vector search | FAISS, NumPy | Finding the most similar passages |
| Answer check | MiniLM cross-encoder on ONNX Runtime | Judging whether a passage answers the question |
| Calculation | Python `decimal` | Exact arithmetic |
| PDF reading | PyMuPDF, PDFium | Extraction, and an independent second reading for the audit |
| Language model, optional | Google Gemini | Selecting quotations, never figures |
| Hosting | Hugging Face Spaces, Gradio | The free public app |
| Quality | pytest, GitHub Actions, pip-audit | Tests, automatic checks and package security |

## Accuracy

The figures were compared with a separate reading of the PDFs by another library.

| Check | Result |
|---|---:|
| Figures that match the PDF | 2,778 of 2,778 |
| Citations with the amount on the cited page | 2,778 of 2,778 |
| Questions correctly refused | 93 of 93 |
| Commentary questions, without Gemini | 119 of 130 |
| Commentary questions, with Gemini | 118 of 130 |

A commentary question passes only if the answer quotes the expected details from the expected page. Some misses quote a valid passage from another page. The [accuracy audit](docs/FINANCIAL_ACCURACY_AUDIT.md) lists the method and every failure.

**No qualified financial analyst has reviewed the answers.**

## API

Programs need a FinRAG key, which the operator creates. The web page needs none.

```python
import requests

reply = requests.post(
    "https://critika-finrag.hf.space/api/query",
    headers={"X-API-Key": "YOUR_KEY"},
    json={"question": "Asian Paints EBITDA growth FY2025"},
    timeout=90,
).json()

if reply["status"] == "answered":
    figure = reply["figures"][0]
    print(figure["value"], figure["unit"])      # -24.3816... %
    print(figure["citations"][0]["page"])       # 223
else:
    print(reply["answer"])                      # why there is no answer
```

| Endpoint | Key | Purpose |
|---|---|---|
| `POST /api/query` | Yes | One question, one JSON answer |
| `POST /api/ask` | Yes | The same engine as an event stream |
| `GET /api/reports` | Yes | The covered reports |
| `GET /api/reports/{key}/pdf` | Yes | An official PDF |
| `GET /health`, `GET /ready` | No | Whether the service runs and is ready |

| Reply field | Meaning |
|---|---|
| `status` | `answered` or `abstained` |
| `answer` | The full text with page references, or the reason for a refusal |
| `figures` | Exact value, unit, basis, formula and the cited lines |
| `citations` | Report, page, exact text and a link to the PDF page |
| `suggestions` | Similar questions that have an answer, after a refusal |
| `context` | Send it with the next question to ask a follow-up |

Add `"cloud": true` to let Gemini select the quotation for commentary. The [API guide](docs/API.md) covers all fields, limits and errors.

## Run it locally

You need Git, Python 3.12 and about 1 GB for the downloads. The commands are for Windows PowerShell.

**1. Get the code and install the packages**

```powershell
git clone https://github.com/kritikamandale/FinRAG.git
cd FinRAG
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock
```

**2. Download the models and the 35 reports, then build the data (once)**

```powershell
python scripts/download_model.py
python scripts/download_reranker.py
python scripts/acquire.py
python -m scripts.refresh --apply
```

**3. Start FinRAG**

```powershell
$env:FINRAG_PAGE = "1"
.\scripts\start.ps1
```

The first start asks for a username and shows your API key once. Save it. Then open http://127.0.0.1:8000 for the web page or http://127.0.0.1:8000/docs for the API documentation.

The script prints a process number (PID). To stop FinRAG, run `Stop-Process -Id` followed by that number.

You can also ask from the command line:

```powershell
python -m finrag "Compare revenue growth" --reports asian-2026 berger-2026
```

## Settings

All settings are optional. Copy `.env.example` to `.env` to set them locally. On Hugging Face, use the settings of the Space.

| Name | Purpose |
|---|---|
| `FINRAG_PAGE` | `1` shows the web page, where visitors ask without a key. On by default in the Space |
| `FINRAG_DOCS` | `0` hides the API documentation |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Allow Gemini to select quotations for API requests with `cloud` |
| `FINRAG_ACCOUNTS` | Accounts of a hosted copy, as digests. Created with `python -m finrag.access --export` |
| `FINRAG_ALLOWED_HOSTS` | Extra hostnames for a custom domain |
| `FINRAG_CORS_ORIGINS` | Web apps on other sites that may call the API |
| `FINRAG_RANKING` | `baseline` (default), `fusion` (adds BM25) or `neural` (adds reranking) |
| `FINRAG_VECTOR_INDEX` | `faiss` (default) or `numpy` |

## Project structure

```text
FinRAG/
├── finrag/             The engine, the API and the web page
├── space/              Files for the Hugging Face Space
├── scripts/            Downloads, data build, Space build and deployment
├── evaluation/         Question sets, independent checks and recorded results
├── tests/              Automated tests
├── docs/               Documentation and screenshots
├── data/               Reports and built data (created locally, not in Git)
├── models/             ONNX models (downloaded, not in Git)
├── .env.example        Template for the settings
└── requirements.lock   Exact package versions
```

## Tests and evaluation

The full suite has 340 tests and needs the downloaded models and data:

```powershell
python -m pytest -q tests
```

The evaluations take longer:

| Command | Checks |
|---|---|
| `python evaluation/accuracy.py` | Every figure and citation against the PDFs |
| `python evaluation/operations.py` | Growth, change and unit questions |
| `python evaluation/verify_operations.py` | Growth and change answers against the PDFs, with a second PDF reader |
| `python -m evaluation.narrative --set fresh4` | Commentary questions of one set |
| `python -m evaluation.run` | The API regression questions |

GitHub Actions checks the packages for known security problems and runs the tests that need no data on every push.

## Deployment

The public app is a Gradio Space on the free ZeroGPU tier of Hugging Face. It uses the CPU only.

```powershell
python -m scripts.bundle
python -m scripts.deploy_space --visibility public
```

The first command builds a 97 MB folder. The second uploads it and waits until the Space runs. It only ever requests the free hardware. Set up the sign-in and the secrets first, as described in the [deployment guide](docs/FINRAG_DEPLOYMENT_GUIDE.md).

## Security and privacy

- **Visitors:** They can only ask questions, at most 20 a minute each. Their questions never go to Gemini.
- **History:** Conversations stay in the open page. They are not saved in the browser or on the server.
- **API keys:** The server stores only digests of keys, never the keys.
- **Secrets:** They belong in `.env` or in the secrets of the Space. Git ignores `.env`, and the upload folder never contains it.
- **Web page:** It runs only its own script and shows answers as plain text.

The [security report](docs/BACKEND_AUDIT_AND_REMEDIATION.md) has the details and the open points.

## Limitations

- FinRAG knows these 35 reports only. It gives no forecasts, share prices or investment advice.
- It understands English only.
- Commentary answers are weaker than figures. A quotation may miss part of what management said or be only loosely related.
- Questions are read with fixed rules, so unusual wording may be refused. In rare cases a question with a false premise gets an answer.
- Growth uses the prior-year column of the same report. Companies sometimes restate it, so it can differ from the figure published a year earlier. The answer says so.
- Always check the cited page before you rely on an answer.

## Troubleshooting

| Problem | Solution |
|---|---|
| The live app takes long to open | It was asleep. Wait until it has started |
| A question is refused | Name the company, the year and the measure, or click a suggestion |
| "Port 8000 already in use" | FinRAG or another program is already running there. Stop it first |
| The local address opens the API documentation instead of the web page | Set `FINRAG_PAGE` to `1` before you start FinRAG |
| The API replies 401 | The key is missing or wrong. Send it as `X-API-Key` |
| The API replies 429 or 503 | Too many requests. Wait a moment and try again |

## Documentation

| Topic | Documents |
|---|---|
| Using FinRAG | [API guide](docs/API.md) · [Deployment guide](docs/FINRAG_DEPLOYMENT_GUIDE.md) · [Storage and recovery](docs/STORAGE_AND_RECOVERY.md) |
| Design | [Architecture](docs/FINRAG_NEW_ARCHITECTURE.md) · [RAG engineering](docs/RAG_ENGINEERING.md) · [Retrieval](docs/RETRIEVAL_ARCHITECTURE.md) · [LangChain](docs/LANGCHAIN_IMPLEMENTATION.md) |
| Financial data | [Reports covered](docs/PAINTS_COMPANY_DATASET.md) · [Ingestion](docs/ANNUAL_REPORT_INGESTION.md) · [Extraction](docs/FINANCIAL_DATA_EXTRACTION.md) · [Calculations](docs/FINANCIAL_CALCULATION_ENGINE.md) · [Citations](docs/CITATION_AND_EXPLAINABILITY.md) · [Glossary](docs/PAINTS_DOMAIN_GLOSSARY.md) |
| Audits | [Financial accuracy](docs/FINANCIAL_ACCURACY_AUDIT.md) · [Project audit](docs/FINAL_PROJECT_AUDIT.md) · [Security and performance](docs/BACKEND_AUDIT_AND_REMEDIATION.md) · [Cleanup](docs/CLEANUP_AND_STORAGE_REPORT.md) |
| Summary | [Project profile](docs/FINRAG_PROJECT_PROFILE.md) |

## Author and licence

Built by Kritika Mandale ([@kritikamandale](https://github.com/kritikamandale)). To report a problem or suggest an improvement, open an [issue](https://github.com/kritikamandale/FinRAG/issues).

The project has no open-source licence yet. Please ask the author before you reuse the code.

The annual reports belong to the companies that published them. This project is not connected to those companies.
