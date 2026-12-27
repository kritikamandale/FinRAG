# FinRAG Production Data Integrity & Ledger Refresh Audit

**Date:** 2026-12-27  
**Scope:** Controlled, targeted production ledger refresh for five company-year records: `shalimar-2024`, `shalimar-2025`, `shalimar-2026`, `asian-2023`, and `nerolac-2026`.  
**Regression control:** `akzo-2026` (plus all other 29 untouched company-year records).

---

## 1. Current Data State

- Git HEAD: `d78fee2` (working tree clean before audit).
- Active production corpus under `data/paints/`:
  - `source/`: 70 files (35 PDFs + 35 sidecar JSONs), 521.71 MB
  - `text/`: 35 files, 32.43 MB
  - `facts/`: 35 files, 1.81 MB
  - `chunks/`: 35 files, 33.85 MB
  - `embeddings/`: 35 files, 35.32 MB
  - `indexes/`: 35 files, 35.32 MB
  - `catalog.json`: 1 file, 38,738 bytes
- Disk space: `D:` **69.53 GB free**, `C:` **172.38 GB free** (ample space for full `facts/` + `catalog.json` backup).
- Existing backup directory: `backup/20261226-235313/` (preserved untouched).
- Running local services detected:
  - FastAPI on `127.0.0.1:8000` (PID `18428`)
  - Next.js on `127.0.0.1:3000` (PID `7780`)
  - Note: `finrag/research.py` and `finrag/api.py` key `catalog.json` and `facts/*.json` caches by `mtime_ns` / `ledger_hash`, so atomic replacements invalidate caches automatically on subsequent requests.

---

## 2. Refresh Script & Execution Flow Analysis

### Why `python -m scripts.refresh --apply` is NOT used
- `scripts/refresh.py:changes()` compares existing on-disk `facts/*.json` SHA-256 digests against `catalog.json["ledger_hash"]`, and checks `text/`, `chunks/`, `embeddings/`, and `indexes/` hashes.
- Read-only check confirmed **`refresh.changes() == {}`**. Because `scripts/refresh.py` does not hash `finrag/ledger.py`, running it would perform **no updates** at all.

### Selected targeted execution path: `finrag.ledger.build(only=TARGETS)`
- Defined in `finrag/ledger.py:267-327`.
- **External/network dependencies:** None. Reads local pinned PDFs, sidecar metadata, `text/*.json`, `catalog.json`, and `scripts/filings.json`; verifies SHA-256 against `scripts/pinned.json` and URL against `scripts/paints.json`.
- **Files modified (strictly bounded to 6 files):**
  - `data/paints/facts/shalimar-2024.json`
  - `data/paints/facts/shalimar-2025.json`
  - `data/paints/facts/shalimar-2026.json`
  - `data/paints/facts/asian-2023.json`
  - `data/paints/facts/nerolac-2026.json`
  - `data/paints/catalog.json` (only the 5 target entries' `ledger_hash`, `tableRows`, and `tables` fields)
- **Write strategy:** `finrag/paints.py:save()` writes to `*.tmp` and executes atomic `tmp.replace(path)` on the same filesystem.
- **Files intentionally left untouched:**
  - All 30 other `data/paints/facts/*.json` files (including `akzo-2026`)
  - All 70 `data/paints/source/*` files (PDFs and metadata)
  - All 35 `data/paints/text/*.json` files
  - All 35 `data/paints/chunks/*.json` files
  - All 35 `data/paints/embeddings/*.npy` files
  - All 35 `data/paints/indexes/*.faiss` files

---

## 3. Full 35-Report Dry-Run Diff Findings

Read-only comparison of `ledger.records()` against all 35 active `facts/*.json` files showed:

- **0 rows removed** across all 35 reports.
- **0 rows altered** across all 35 reports.
- **13 reports** would gain rows under a full un-scoped `ledger.build()`:
  - **5 targeted reports (18 new rows total):**
    - `shalimar-2024` (`103 → 107`, +4): `consolidated`/`standalone` `depreciation` (FY2023, FY2024)
    - `shalimar-2025` (`103 → 107`, +4): `consolidated`/`standalone` `depreciation` (FY2024, FY2025)
    - `shalimar-2026` (`101 → 105`, +4): `consolidated`/`standalone` `depreciation` (FY2025, FY2026)
    - `asian-2023` (`112 → 114`, +2): `consolidated` `non-current borrowings` (FY2022, FY2023)
    - `nerolac-2026` (`101 → 105`, +4): `consolidated`/`standalone` `other dues` (FY2025, FY2026)
  - **8 out-of-scope reports (NOT refreshed in this task):**
    - `asian-2024` (+2 standalone `other dues`), `asian-2025` (+2 standalone `other dues`)
    - `nerolac-2022`, `nerolac-2023`, `nerolac-2024`, `nerolac-2025` (+4 each `other dues`)
    - `sirca-2025` (+4 `other dues`), `sirca-2026` (+2 standalone `other dues`)
- **22 remaining reports (including `akzo-2026`):** zero differences (byte-for-byte logic equivalence).

Restricting `ledger.build(only=TARGETS)` ensures **none** of the 8 out-of-scope reports are modified.

---

## 4. Independent Source PDF Verification (PDFium)

All **18** new rows across the 5 target filings were checked against the original PDFs using `pypdfium2` (independent of PyMuPDF ingestion):

- **18/18** numeric values located verbatim on their cited physical PDF page (`pdfium=True`).
- **18/18** `text` strings verified as exact substrings of the extracted page side (`substr=True`), preserving `verify()` compatibility.
- **Note on `shalimar-2026` consolidated EBITDA:** FinRAG computes `EBITDA = PBT + finance costs + depreciation` (including exceptional items, per the documented formula and UI disclaimer). On `shalimar-2026` p. 190, `PBT = -65.39`, `finance costs = 25.34`, `depreciation = 19.57`, giving `-20.48 INR crore`. Shalimar's summary table on p. 36 prints `-15.87` (before `4.60` crore exceptional items; `-60.79 + 25.34 + 19.57 = -15.88`, 0.01 rounding).

---

## 5. Risks & Rollback Strategy

- **Risk 1 — Partial write across the 5-file loop:** `ledger.build(only=TARGETS)` writes each `facts/{key}.json` inside the loop and updates `catalog.json` at the end. Mitigated by (a) isolated working-copy dry run first, (b) full verified backup of `data/paints/facts/` (all 35 files) + `data/paints/catalog.json` prior to production execution, and (c) automatic rollback on any exception.
- **Risk 2 — Stale in-memory cache in running API server (PID 18428):** Mitigated by `mtime_ns`-keyed `catalog()` cache and `ledger_hash`-keyed `facts()` cache; live read-only check post-refresh recommended.
- **Rollback:** Copy backed-up `facts/*.json` and `catalog.json` from `backup/refresh-<timestamp>/` back to `data/paints/` and verify SHA-256 checksums against `manifest.json`.

---

## 6. Execution & Validation Plan

1. **Phase 2 (Backup):** Copy all 35 `data/paints/facts/*.json` files + `data/paints/catalog.json` to `backup/refresh-<timestamp>/` (outside `data/paints/`), compute and verify SHA-256 checksums, sizes, and UTC timestamps; also record baseline SHA-256 checksums of all 35 `source/*.pdf`, `text/*.json`, `chunks/*.json`, `embeddings/*.npy`, and `indexes/*.faiss`.
2. **Phase 3 (Isolated copy run):** Copy `catalog.json`, `facts/`, `text/`, `source/` (target 5 only) into a temp directory, execute `ledger.build(only=TARGETS)` there, diff every file, row, and `catalog.json` field against production.
3. **Phase 4 (Production refresh):** Execute `ledger.build(only=TARGETS)` against active `data/paints/` only after backup and isolated diff pass; immediately verify all 30 untouched `facts/*.json` + all 35 `source/`, `text/`, `chunks/`, `embeddings/`, `indexes/` checksums match pre-refresh values.
4. **Phase 5 (Reconciliation):** Verify `shalimar-2024/2025/2026`, `asian-2023`, `nerolac-2026`, and `akzo-2026` calculations and PDF pages.
5. **Phase 6 (Application verification):** Run `pytest -q`, 100-case API regression, narrative evaluations, targeted `ask()` queries for the 5 refreshed records (and `akzo-2026`), and `scripts.refresh` read-only check.
6. **Phase 7 (Final report):** Write `docs/FINRAG_PRODUCTION_REFRESH_REPORT.md` with exact measurements, reconciliation, and rollback instructions.
