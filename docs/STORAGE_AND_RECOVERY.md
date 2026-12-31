# Storage, model loading and recovery

## What is stored where

| Data | Local folder | In the deployment | Can it be rebuilt? |
|---|---|---|---|
| Official PDFs | `data/paints/source` | No, fetched on request | Yes, from `scripts/paints.json`, if the company still publishes the same file |
| Page text | `data/paints/text` | Packed | Yes, from the PDFs |
| Statement ledger | `data/paints/facts` | Packed | Yes, from the page text |
| Passages | `data/paints/chunks` | Packed | Yes, from the page text |
| Embeddings | `data/paints/embeddings` | Yes | Yes, with the model |
| Catalog and hashes | `data/paints/catalog.json` | Yes | Yes |
| Models | `models` | Yes | Yes, pinned downloads |
| Reference texts for the accuracy audit | `data/reference` | No | Yes, from the PDFs |
| Accounts | `data/accounts` | No, `FINRAG_ACCOUNTS` instead | No. Keep a private copy or issue new keys |

Keep a backup of `data/paints/source`. A company can remove or replace a PDF, and a changed file is refused.

## Persistent and temporary files

Everything the engine needs is uploaded with the Space, so a restart loses no evidence. At run time it writes only downloaded PDFs, to the system temporary folder, limited to 150 MB. Sessions, rate limits and caches are in memory and start empty.

This suits Hugging Face Spaces, whose disk is [not persistent](https://huggingface.co/docs/hub/spaces-storage). The evidence is small enough to live in the Space's own repository, so no separate data store or download at startup is needed.

## Sizes and speed

Measured on Linux with Python 3.12 and the packages the Space installs. A Space can be slower.

| Part of the Space | MB |
|---|---:|
| Python packages. Gradio 79, ONNX Runtime 73, FAISS 69, pandas 45 | 479 |
| Models. Embeddings 34, reranker 23 | 58.6 |
| Embeddings, one 384-number vector for each passage | 37.0 |
| Passages, page text and ledger, packed | 19.3 |
| Code, settings and evaluation results | 0.6 |
| **Total** | **594** |

| Measure | Result |
|---|---:|
| Start until ready | 7 to 11 s |
| Loading and indexing all 35 reports | 0.5 s |
| Memory after the start, and at most | 203 and 426 MB |
| Figure question, p50 and p95 | 10 and 41 ms |
| Commentary question, p50 and p95 | 110 and 205 ms |
| First commentary question | 0.7 s |
| One commentary question over 35 reports | 2.1 s |
| Six requests at once, slowest | 0.4 s |

The earlier limit of 512 MB came from other hosts. Gradio and its packages add about 270 MB. A Space has [50 GB of temporary disk by default](https://huggingface.co/docs/hub/spaces-overview).

## Model loading

The embedding model loads with the first commentary question, and the reranker with the first question that uses it. Figure questions need neither. Nothing is downloaded at run time except PDFs.

## Check and repair

```powershell
python -m scripts.refresh
```

This lists missing or changed artifacts and writes nothing.

```powershell
python -m scripts.refresh --apply
```

This rebuilds only those artifacts. Unchanged reports are skipped. A changed PDF or page text is never rebuilt over: restore it from the backup, or review and pin the new file first.

| Problem | What the engine does | Fix |
|---|---|---|
| A file is missing, cut off or edited | Uses no figure or quotation from it, and `/ready` reports missing files | `python -m scripts.refresh --apply`, then rebuild the deployment |
| The model is missing | Commentary questions fail safely, figures still work | `python scripts/download_model.py` |
| FAISS cannot load | Uses NumPy with the same results and logs `faiss_missing` | Reinstall `requirements.lock` |
| Gemini is down | Reports it. Local answers are unaffected | Send `cloud: false` |
| A bad release | | Upload the previous `dist/finrag`, or revert the commit in the Space's history |

## Add a report

1. Add its official link to `scripts/paints.json` and its disclosure record to `scripts/filings.json`.
2. Download it, compare it with the exchange filing by hand, and add its SHA-256 to `scripts/pinned.json`.
3. Set its statement pages in `finrag/sectors.py`.
4. Run `python -m scripts.refresh --apply`, then the tests, `python evaluation/accuracy.py` and `python evaluation/verify_operations.py`.
