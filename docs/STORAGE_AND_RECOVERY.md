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

| Part of the Space | Before, MB | Now, MB |
|---|---:|---:|
| Gradio and its packages, such as NumPy 53 and pandas 45 | 268 | 268 |
| Packages that FinRAG adds, such as ONNX Runtime 73, FAISS 69, zstandard 23 | 195 | 195 |
| Compiled Python files | 16 | 16 |
| Models. Embeddings 34, answer check 23 | 58.6 | 58.6 |
| Embeddings, one 384-number vector for each passage | 37.0 | 18.5 |
| Passages, page text and ledger, packed | 19.3 | 19.3 |
| Code, settings and evaluation results | 0.6 | 0.4 |
| **Total** | **594** | **576** |

| Measure | 12 CPUs | 2 CPUs |
|---|---:|---:|
| Start until ready | 5 s | 4 s |
| Memory after the start | 201 MB | 201 MB |
| Highest memory, all 35 reports in use | 440 MB | 441 MB |
| Figure question, p50 and p95 | 12 and 38 ms | 10 and 47 ms |
| Topic question, p50 and p95 | 62 and 113 ms | 153 and 269 ms |
| Specific open question, p50 and p95 | 163 and 214 ms | 467 and 720 ms |
| One question over 35 reports | 1.9 s | 2.2 s |
| Six open questions at once, slowest | 0.7 s | 2.4 s |

### What was reduced, and what was not

- **Vectors** are stored and searched in half precision. No commentary result changed.
- **Memory** peaked at 484 MB when the answer check was added. It is 440 MB now, because models run one at a time and Linux returns freed memory. That is 14 MB more than before the check. Gradio and pandas alone need about 155 MB.
- **Packages** could not be reduced safely. Hugging Face installs Gradio with all its packages itself. `zstandard` comes with LangChain.
- **FAISS** is the one large package that could go. NumPy is built in as a replacement with practically the same results, and 69 MB would be saved. It stays because FAISS is a requirement of this project.

A Space has [16 GB of memory and 50 GB of temporary disk by default](https://huggingface.co/docs/hub/spaces-overview), so neither value is near a limit. Hugging Face does not state whether ZeroGPU Spaces get the same.

## Model loading

The embedding model and the answer check load with the first commentary question. Figure questions need neither. Nothing is downloaded at run time except PDFs. `/ready` reports whether both models are in place.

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
| The embedding model is missing | Commentary questions fail safely, figures still work | `python scripts/download_model.py` |
| The answer check is missing | Only questions with known topic words are searched, and false premises are caught less often | `python scripts/download_reranker.py` |
| FAISS cannot load | Uses NumPy with the same results and logs `faiss_missing` | Reinstall `requirements.lock` |
| Gemini is down | Reports it. Local answers are unaffected | Send `cloud: false` |
| A bad release | | Upload the previous `dist/finrag`, or revert the commit in the Space's history |

## Add a report

1. Add its official link to `scripts/paints.json` and its disclosure record to `scripts/filings.json`.
2. Download it, compare it with the exchange filing by hand, and add its SHA-256 to `scripts/pinned.json`.
3. Set its statement pages in `finrag/sectors.py`.
4. Run `python -m scripts.refresh --apply`, then the tests, `python evaluation/accuracy.py` and `python evaluation/verify_operations.py`.
