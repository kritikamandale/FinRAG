# FinRAG

**Ask questions about the annual reports of seven listed Indian paint companies, and get answers that cite the page.**

[Open the app](https://critika-finrag.hf.space) · [API documentation](https://critika-finrag.hf.space/docs) · [All documents](#documentation)

![FinRAG home page with example questions and pick lists](docs/images/home.png)

## Contents

- [Overview](#overview)
- [Use the app](#use-the-app)
- [What you can ask](#what-you-can-ask)
- [Accuracy](#accuracy)
- [How it works](#how-it-works)
- [Use the API](#use-the-api)
- [Run it locally](#run-it-locally)
- [Settings](#settings)
- [Project structure](#project-structure)
- [Tests](#tests)
- [Deployment](#deployment)
- [Security](#security)
- [Limitations](#limitations)
- [Documentation](#documentation)

## Overview

FinRAG is a retrieval-augmented generation (RAG) system for financial reports. It differs from a general chatbot in three ways:

- **Figures are never written by a language model.** They come from a ledger of audited statement lines and are calculated with exact decimal arithmetic.
- **Every answer names its source.** Figures and quotations link to the page in the official PDF.
- **It refuses when the evidence is missing.** Instead of guessing, it says what it could not find.

| Coverage, FY2022 to FY2026 | |
|---|---:|
| Companies | 7 |
| Annual reports | 35 |
| PDF pages | 9,077 |
| Statement rows, including prior-year columns | 3,478 |
| Searchable passages | 24,112 |

The companies are Asian Paints, Berger Paints India, Kansai Nerolac Paints, Indigo Paints, Akzo Nobel India (JSW Dulux in FY2026), Shalimar Paints and Sirca Paints India.

## Use the app

Open **https://critika-finrag.hf.space**. You need no account and no key.

1. Type a question, click an example, or choose a company, a topic and a year from the lists.
2. Read the answer. Click a page number to open that page of the report.
3. Ask a follow-up, such as "What about Berger?".
4. Click **History** to return to an earlier conversation and continue it. History lasts until you refresh or close the page.

![Revenue of Asian Paints and Berger Paints over five years, with a page link for every figure](docs/images/answer.png)

After 48 hours without visitors the app goes to sleep. The next visit then has to wait for it to start.

## What you can ask

| Kind | Example |
|---|---|
| Amount or ratio | Berger current ratio and profit after tax FY2026 |
| Growth | Asian Paints EBITDA growth FY2025 |
| Change in rupees | How many lakh did Asian Paints revenue change in FY2025? |
| Change in a margin | Nerolac net profit margin percentage point change FY2026 |
| Comparison or trend | Compare Asian Paints and Berger revenue from FY2023 to FY2026 |
| Ranking | Which company had the highest revenue in FY2026? |
| What management said | What did Berger say about raw material prices in FY2026? |
| Open question | Why did demand for UV LED inks rise at Akzo Nobel in FY2025? |
| Follow-up, one at a time | "What about FY2025?", then "Add Berger", then "Switch to standalone" |

Naming the company, the year and the measure gives the best results. Small typing mistakes are corrected, and the app shows how it read the question. If a question is unclear, FinRAG asks back or suggests similar questions that it can answer. "Profit", for example, can mean before or after tax.

## Accuracy

Each figure was compared with a separate reading of the PDFs by another library.

| Check | Result |
|---|---:|
| Figures that match the PDF | 2,778 of 2,778 |
| Citations with the amount on the cited page | 2,778 of 2,778 |
| Questions correctly refused | 93 of 93 |
| Commentary questions, without Gemini | 119 of 130 |
| Commentary questions, with Gemini | 118 of 130 |

A commentary question passes only if the answer quotes the expected details from the expected page. Some misses quote a valid passage from another page. The [accuracy audit](docs/FINANCIAL_ACCURACY_AUDIT.md) lists the method and every failure.

**No qualified financial analyst has reviewed the answers.**

## How it works

```mermaid
flowchart LR
  subgraph Prepare["Prepared once, offline"]
    PDF[35 official PDFs] --> TXT[Page text]
    TXT --> LED[Statement ledger]
    TXT --> EMB[Passages and embeddings]
  end
  subgraph Answer["For each question"]
    Q[Question] --> P{What is asked?}
    P -->|Figure| L[Look up ledger lines] --> D[Exact calculation]
    P -->|Commentary| V[Search passages] --> R[Rank and check]
    P -->|Unclear or unsupported| N[Explain, give no figure]
    D --> C[Verify citations]
    R --> C
    C --> A[Answer with page links]
  end
  LED -.-> L
  EMB -.-> V
```

| Step | What happens | Code in `finrag/` |
|---|---|---|
| Ingestion | Reads the PDFs, extracts statement lines and splits the text into passages | `paints` `ledger` `disclosures` `sectors` `paint_index` |
| Understanding | Recognises companies, years, measures, units and follow-ups with fixed rules, and corrects typing mistakes | `intent` `operations` `conversation` `spelling` `glossary` |
| Suggestions | After a refusal, finds similar questions by meaning with the embedding model. The user chooses | `suggest` |
| Calculation | Computes ratios, growth and changes with exact decimals | `ratios` |
| Search | Combines BGE-small embeddings in FAISS with keyword scores | `encoder` `research` `ranking` |
| Answer check | A small ONNX model rejects passages that do not answer the question | `ranking` |
| Quotation, optional | Gemini picks the sentence to quote. It never supplies figures | `provider` |
| Service | API, web page, sign-in and limits | `api` `page.html` `access` `filings` `telemetry` |

More detail: [architecture](docs/FINRAG_NEW_ARCHITECTURE.md), [retrieval](docs/RETRIEVAL_ARCHITECTURE.md) and [calculations](docs/FINANCIAL_CALCULATION_ENGINE.md).

## Use the API

Programs need a FinRAG key, which the operator creates.

```python
import requests

reply = requests.post(
    "https://critika-finrag.hf.space/api/query",
    headers={"X-API-Key": "YOUR_KEY"},
    json={"question": "Asian Paints EBITDA growth FY2025"},
    timeout=90,
).json()

figure = reply["figures"][0]
print(figure["value"], figure["unit"])      # -24.3816... %
print(figure["citations"][0]["page"])       # 223
```

| Reply field | Meaning |
|---|---|
| `status` | `answered` or `abstained` |
| `answer` | The full text with page references, or the reason for a refusal |
| `figures` | Exact value, unit, basis, formula and the cited lines |
| `citations` | Report, page, exact text and a link to the PDF page |
| `context` | Send it with the next question to ask a follow-up |

Add `"cloud": true` to let Gemini pick the quotation for commentary. All endpoints are described in the [API guide](docs/API.md) and at [`/docs`](https://critika-finrag.hf.space/docs).

## Run it locally

You need Windows, Python 3.12 and about 1 GB for the downloads. Run these commands in the project folder:

```powershell
# 1. Install
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock

# 2. Download the models and the 35 reports, then build the data (once)
python scripts/download_model.py
python scripts/download_reranker.py
python scripts/acquire.py
python -m scripts.refresh --apply

# 3. Start
$env:FINRAG_PAGE = "1"
.\scripts\start.ps1
```

The first start asks for a username and shows your API key once. Save it. Then open:

- **Web page:** http://127.0.0.1:8000
- **API documentation:** http://127.0.0.1:8000/docs

To add an account, run `python -m finrag.access username`. To ask from the command line:

```powershell
python -m finrag "Compare revenue growth" --reports asian-2026 berger-2026
```

## Settings

All settings are optional. Copy `.env.example` to `.env` to set them locally. On Hugging Face, use the settings of the Space.

| Name | Purpose |
|---|---|
| `FINRAG_PAGE` | `1` shows the web page, where visitors ask without a key. On by default in the Space |
| `FINRAG_DOCS` | `0` hides the API documentation |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Allow Gemini to pick quotations for API requests with `cloud` |
| `FINRAG_ACCOUNTS` | Accounts of a hosted copy, as digests. Created with `python -m finrag.access --export` |
| `FINRAG_ALLOWED_HOSTS` | Extra hostnames for a custom domain |
| `FINRAG_CORS_ORIGINS` | Web apps on other sites that may call the API |
| `FINRAG_RANKING` | `baseline` (default), `fusion` or `neural` |
| `FINRAG_VECTOR_INDEX` | `faiss` (default) or `numpy` |

## Project structure

```text
finrag/        The engine, the API and the web page
space/         Files for the Hugging Face Space
scripts/       Downloads, data build, Space build and deployment
evaluation/    Question sets, independent checks and recorded results
tests/         Automated tests
docs/          Documentation
data/          Reports and built data (created locally, not in Git)
models/        ONNX models (downloaded, not in Git)
```

## Tests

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

## Deployment

FinRAG runs as a public Gradio Space on the free ZeroGPU tier of Hugging Face. It uses the CPU only.

```powershell
python -m scripts.bundle
python -m scripts.deploy_space --visibility public
```

The first command builds a 97 MB folder. The second uploads it and waits until the Space runs. It only ever requests the free hardware. The [deployment guide](docs/FINRAG_DEPLOYMENT_GUIDE.md) covers sign-in, secrets, live tests and common errors.

## Security

- Visitors of the web page can only ask questions. They never use Gemini and are limited to 20 questions a minute each.
- The API needs a key. Only digests of keys are stored.
- Secrets belong in `.env` or in the secrets of the Space. Git ignores `.env`, and the upload folder never contains it.
- The web page runs only its own script and shows answers as plain text.

The [security report](docs/BACKEND_AUDIT_AND_REMEDIATION.md) has the details and the open points.

## Limitations

- FinRAG knows these 35 reports only. It gives no forecasts, share prices or investment advice.
- Commentary answers are weaker than figures. A quotation may miss part of what management said or be only loosely related.
- Questions are read with fixed rules, so unusual wording may be refused. In rare cases a question with a false premise gets an answer.
- Growth uses the prior-year column of the same report. Companies sometimes restate it, so it can differ from the figure published a year earlier. The answer says so.
- Always check the cited page before you rely on an answer.

## Documentation

| Topic | Documents |
|---|---|
| Using FinRAG | [API guide](docs/API.md) · [Deployment guide](docs/FINRAG_DEPLOYMENT_GUIDE.md) · [Storage and recovery](docs/STORAGE_AND_RECOVERY.md) |
| Design | [Architecture](docs/FINRAG_NEW_ARCHITECTURE.md) · [RAG engineering](docs/RAG_ENGINEERING.md) · [Retrieval](docs/RETRIEVAL_ARCHITECTURE.md) · [LangChain](docs/LANGCHAIN_IMPLEMENTATION.md) |
| Financial data | [Reports covered](docs/PAINTS_COMPANY_DATASET.md) · [Ingestion](docs/ANNUAL_REPORT_INGESTION.md) · [Extraction](docs/FINANCIAL_DATA_EXTRACTION.md) · [Calculations](docs/FINANCIAL_CALCULATION_ENGINE.md) · [Citations](docs/CITATION_AND_EXPLAINABILITY.md) · [Glossary](docs/PAINTS_DOMAIN_GLOSSARY.md) |
| Audits | [Financial accuracy](docs/FINANCIAL_ACCURACY_AUDIT.md) · [Project audit](docs/FINAL_PROJECT_AUDIT.md) · [Security and performance](docs/BACKEND_AUDIT_AND_REMEDIATION.md) · [Cleanup](docs/CLEANUP_AND_STORAGE_REPORT.md) |
| Summary | [Project profile](docs/FINRAG_PROJECT_PROFILE.md) |

## Author

Built by Kritika Mandale ([@kritikamandale](https://github.com/kritikamandale)).

The annual reports belong to the companies that published them. This project is not connected to those companies.
