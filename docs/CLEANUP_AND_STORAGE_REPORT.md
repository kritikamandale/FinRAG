# Cleanup and storage report

31 December 2026. 1.83 GB and about 21,900 files were removed. All 35 reports, the data in use, the accounts and the study guide were kept.

## How each item was checked

1. Every file was hashed and compared with the data in use.
2. Code, tests, scripts and settings were searched for references.
3. Files that existed nowhere else were packed into `backup/cleanup-20261231.zip` (26 MB). The archive was reopened and every file compared before anything was deleted.
4. Imports and all tests ran after the removal.

## Removed folders

| Path | MB | Why it was not needed |
|---|---:|---|
| `backup/five-year-20261227-175423` | 752.4 | Copy of the current data, models and PDFs, with old code |
| `data/paints_three_year` | 460.1 | Earlier 21-report version. All its PDFs are among the current 35 |
| `.study` | 410.9 | An old test environment, a code checker and draft images |
| `backup/phase5b-ui` | 80.8 | Old web page and its build cache |
| `data/ir` | 58.3 | Download cache. Its 34 MB of reference texts moved to `data/reference` |
| `data/paints/indexes` | 37.0 | FAISS files identical to the embeddings. Indexes are built in memory |
| `data/paints_three_year_audit` | 24.6 | Phase 5 candidates and reports, kept in the archive |
| `backup/refresh-20261227-095625`, `backup/phase5b-source`, `backup/frontend-vercel-link` | 2.3 | Old copies and a link to the deleted web project |
| `data/browser-results`, screenshots, logs, font packages | 7 | Left over from the old web page |
| 12 empty `data` folders and tool caches | 0 | Empty |

## Removed modules

The API and its tools import none of these. Only each other and their own tests did.

| Module | Purpose in the old version |
|---|---|
| `finrag/answers.py` | Answer texts for uploaded PDFs |
| `finrag/extract.py` | Table extraction for uploads |
| `finrag/finance.py` | Earlier calculations |
| `finrag/index.py` | Index of an uploaded PDF |
| `finrag/ingest_worker.py` | Background upload |
| `finrag/narrative.py` | Earlier commentary answers |
| `finrag/query.py` | Earlier question parser |
| `finrag/rag_chain.py` | Earlier pipeline |
| `finrag/retrievers.py` | Earlier retrievers |
| `finrag/statements.py` | Earlier statement parser |

Their tests went with them: `test_finrag`, `test_finance`, `test_pipeline` and parts of three other files. The refusal test for unknown ratios was rewritten for the current engine.

## Other removed files

- **Hosting:** `compose.yaml`, `deploy/Dockerfile`, `deploy/.dockerignore`, and all Railway, Vercel and Render settings in the code.
- **Web page:** `frontend/`, its browser tests and five design documents.
- **Evaluation:** ten superseded result files and the RAGAS script, whose environment was gone.
- **Documents:** eight historical reports, a pointer file, and the old evaluation report, which the [accuracy audit](FINANCIAL_ACCURACY_AUDIT.md) replaces.
- **Fixture:** `scripts/make_sample.py` and `examples/`.

Files that were tracked by Git can also be restored from its history.

## Online services

| Service | Identified by | Result |
|---|---|---|
| Railway service `finrag` in project `celebrated-youth` | Its address and the only service in the project | Deleted. The empty project remains |
| Vercel project `finrag` | Same project ID as this repository's link file | Deleted. Its addresses return 404 |

Neither held data that is missing here. The other Vercel projects were not touched.

## The first version of the project

`backup/us-version-20261226-clean.zip` (220 MB) holds the earlier version with US companies, without credentials.

The original archive, `snapshot.zip` (354 MB, 640 files), contained an old account file and the previous Gemini key. It was deleted on 1 January 2027 with the owner's agreement, after Google refused the old key and the copy was checked again. Its file list remains in `backup/20261226-235313/inventory.json`.

| Kept, 513 files | Left out, 127 files |
|---|---|
| Source code, tests, scripts and the old web page | `.env` and the account file |
| 33 annual reports of US companies and one sample PDF | Draft images and a code checker, 64 files |
| Extracted data, embeddings and metadata of those reports | Logs, 29 files |
| All evaluation reports and results | Screenshots and fonts, 29 files |
| The study guide | Two model files identical to the current ones, and one duplicate PDF |

Every kept file was compared with the original by SHA-256, and with the inventory from 26 December. No credential was found in it, including inside Word files and nested archives. The compressed text inside the PDFs, which are published reports, was not searched.

## Credentials in the backups

| Finding | Where | Assessment |
|---|---|---|
| Previous Gemini API key | `snapshot.zip`, file `.env` | Replaced, and the archive is deleted. It never was in Git or in an upload |
| Login record | `snapshot.zip`, `data/accounts` | Deleted with the archive. SHA-256 of a random 256-bit key. The key cannot be recovered from it |
| Google Maps key | `cleanup-20261231.zip`, a saved web page | Public key of the Dulux India website, not yours. Removed from the archive |
| Nine other matches | Old source code | Program code that only looks like a secret |

All 13 commits in the Git history were searched as well. They contain no key.

## Storage now

| Part | MB |
|---|---:|
| Original PDFs | 547 |
| Python environment | 638 |
| Backups | 246 |
| Page text, passages, embeddings and ledger | 90 |
| Reference texts for the audit | 34 |
| Models | 59 |
| Built Space folder | 97 |
| Code, tests, documents and evaluation | 4 |
