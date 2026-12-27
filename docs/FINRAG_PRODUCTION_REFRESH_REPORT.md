# FinRAG Production Ledger Refresh Report

**Date:** 2026-12-27  
**Audit reference:** [FINRAG_PRODUCTION_REFRESH_AUDIT.md](FINRAG_PRODUCTION_REFRESH_AUDIT.md)  
**Git HEAD:** `d78fee2` (no commits, pushes, or deployments performed)

---

## 1. Executive Summary

- **Refresh completed:** **Yes** — targeted ledger rebuild applied strictly to the five intended filings (`shalimar-2024`, `shalimar-2025`, `shalimar-2026`, `asian-2023`, `nerolac-2026`).
- **Production data integrity preserved:** **Yes** — all 30 untouched `data/paints/facts/*.json` files (including `akzo-2026` at 100/100 rows) and all 210 protected files across `source/`, `text/`, `chunks/`, `embeddings/`, and `indexes/` match their pre-refresh SHA-256 checksums and byte sizes exactly.
- **Independent PDFium token verification:** **3,450 / 3,450** numeric tokens checked across all 35 active reports (**0 issues**; up from 3,432 by exactly the 18 added rows).
- **Formula coverage gain (read-only delta vs committed `evaluation/coverage.json`):** **+20** newly calculable metric combinations (`1,111 → 1,131` of 1,360 eligible combinations).

---

## 2. Backup Details

- **Backup location:** `D:\Projects\Fintech\backup\refresh-20261227-095625` (outside `data/paints/`).
- **Manifest:** `D:\Projects\Fintech\backup\refresh-20261227-095625\manifest.json`.
- **Files backed up:** **36 files** (`catalog.json` + all 35 `facts/*.json` files), preserving directory structure.
- **Protected baseline fingerprints recorded:** **210 files** (`source/`, `text/`, `chunks/`, `embeddings/`, `indexes/`).
- **SHA-256 + byte-size verification:** **PASS** (36/36 backed-up files verified before production refresh; 210/210 protected files + 30/30 untouched facts files verified after production refresh).
- **Disk space prior to backup:** `D:` 69.53 GB free, `C:` 172.38 GB free.

---

## 3. Refresh Details

- **Why `scripts/refresh.py --apply` was not used:** `refresh.changes()` returned `{}` because it compares on-disk `facts/*.json` digests against `catalog.json["ledger_hash"]` rather than detecting changes to `finrag/ledger.py`.
- **Exact execution method:**
  1. Dry-run diff of `ledger.records()` across all 35 filings (confirmed 0 removed, 0 altered; identified 8 out-of-scope reports that would have gained wrapped `other dues` rows under an unscoped rebuild).
  2. Isolated working-copy run of `finrag.ledger.build(only={"shalimar-2024", "shalimar-2025", "shalimar-2026", "asian-2023", "nerolac-2026"})` with `paints.BASE` and `ledger.BASE` redirected to a temporary directory. Confirmed exact diff (+18 rows, 0 removed, 0 altered, only `ledger_hash` and `tableRows` changed in `catalog.json`, `akzo-2026` byte-identical).
  3. Targeted production run of `finrag.ledger.build(only={"shalimar-2024", "shalimar-2025", "shalimar-2026", "asian-2023", "nerolac-2026"})` using atomic `*.tmp` → `.replace()` writes via `finrag.paints.save()`, wrapped with automatic SHA-256-verified rollback on any exception.
- **External API / network calls:** None.

### Files Modified (6 files only)

| File | Post-Refresh Size (bytes) | Post-Refresh SHA-256 | Row Change |
|---|---:|---|---|
| `data/paints/catalog.json` | 38,738 | `374e6c9322b57a88f8c0be0edf56791ad1b28cccba15ef07b209f1d7f41946fa` | Updated 5 entries (`ledger_hash`, `tableRows` only) |
| `data/paints/facts/shalimar-2024.json` | 57,121 | `b95e453fed77de51eedd2c263a20841381df9efbfd94e2ad442741c8e1276e41` | 103 → 107 (+4) |
| `data/paints/facts/shalimar-2025.json` | 56,339 | `07f989b54778863e3e4623e6c9bde2dc6bf4eff0b160288b2d5c7d72b21ab9f5` | 103 → 107 (+4) |
| `data/paints/facts/shalimar-2026.json` | 60,226 | `b3ab0e509008a1429543b65831f3d1e6190ec99ec38a72d39b22670bfeaaa7ab` | 101 → 105 (+4) |
| `data/paints/facts/asian-2023.json` | 61,759 | `396b2931d2ed1b9e508bf83853c3387a493ad40229c365ec28538df7f5de8485` | 112 → 114 (+2) |
| `data/paints/facts/nerolac-2026.json` | 63,822 | `5e983d3b7de21fc9530549ddb15386c69c1d9b1db5f01598617051ba000bb85b` | 101 → 105 (+4) |

### Files Intentionally Left Unchanged
- `data/paints/facts/akzo-2026.json` (`51,788` bytes, SHA-256 `32f84b8fc26f6109dc34175ec4a4e91e99d4bb85cfe97900c5ec6ea6914656d8`, 100/100 rows)
- 29 other `data/paints/facts/*.json` files (including the 8 out-of-scope reports that could gain wrapped `other dues` in a separate future refresh)
- All 70 `data/paints/source/*` files (PDFs + sidecars)
- All 35 `data/paints/text/*.json` files
- All 35 `data/paints/chunks/*.json` files
- All 35 `data/paints/embeddings/*.npy` files
- All 35 `data/paints/indexes/*.faiss` files
- `evaluation/coverage.json`, `evaluation/page_audit.json`, and all historical evaluation JSON files
- `finrag/`, `frontend/`, and `scripts/` source code

### Unexpected Changes
- **None** in production. `refresh.changes()` returned `{}` immediately after execution.

---

## 4. Financial Reconciliation (Active Production Data via `finrag.research.ask()`)

### A. Shalimar Paints FY2024–FY2026

| Filing | Basis | Added Depreciation (INR cr) | Source Page | Calculated EBITDA (INR cr) | Formula Inputs (PBT + Fin + Dep) | Reference / Reported | Difference |
|---|---|---:|---:|---:|---|---|---|
| `shalimar-2024` | Consolidated | 14.84 (FY23: 12.71) | p. 193 | **-46.0500** | `-73.85 + 12.96 + 14.84` | -46.05 | 0.00 |
| `shalimar-2024` | Standalone | 14.82 (FY23: 12.69) | p. 128 | **-45.9700** | `-73.75 + 12.96 + 14.82` | -45.97 | 0.00 |
| `shalimar-2025` | Consolidated | 15.77 (FY24: 14.84) | p. 188 | **-46.8400** | `-80.16 + 17.55 + 15.77` | -46.84 | 0.00 |
| `shalimar-2025` | Standalone | 15.75 (FY24: 14.82) | p. 120 | **-46.8100** | `-80.11 + 17.55 + 15.75` | -46.81 | 0.00 |
| `shalimar-2026` | Consolidated | 19.57 (FY25: 15.78) | p. 190 | **-20.4800** | `-65.39 + 25.34 + 19.57` | -20.48 (after 4.60 cr exceptional item; p. 36 prints -15.87 before exceptional items) | 0.00 (formula includes exceptional items, as documented) |
| `shalimar-2026` | Standalone | 19.53 (FY25: 15.75) | p. 123 | **-18.5500** | `-63.34 + 25.26 + 19.53` | -18.54 (p. 36) | -0.01 (rounding) |

Also restored for all 3 Shalimar years (consolidated and standalone): `EBITDA margin` (`-8.6089%` / `-8.5940%`, `-7.8189%` / `-7.8139%`, `-3.5578%` / `-3.2599%`) and `operating expenses` (`589.08` / `589.05`, `655.74` / `655.73`, `598.03` / `589.84` INR crore).

### B. Asian Paints FY2023
- Added `consolidated` `non-current borrowings`: **76.15 INR crore** (FY2022: **44.54 INR crore**) on **p. 189** (`orig='Report Borrowings 16'`), PDFium-verified `True`, exact substring `True`, no duplicates.
- Active `ask("consolidated debt to equity", ["asian-2023"])`: **`0.0591 x`** (`(896.06 + 76.15) / 16,445.89 = 0.05911568...`, all inputs from **p. 189**, `consolidated` basis).

### C. Kansai Nerolac FY2026
- Added wrapped `other dues`:
  - `consolidated`: **1,088.24 INR crore** (FY2025: **1,064.77 INR crore**), **p. 338**, PDFium-verified `True`, exact substring `True`.
  - `standalone`: **1,001.75 INR crore** (FY2025: **989.84 INR crore**), **p. 272**, PDFium-verified `True`, exact substring `True`.
- Active `ask("consolidated payables", ["nerolac-2026"])`: **`1,164.6600 INR crore`** (`micro dues 76.42 + other dues 1,088.24`, **p. 338**, `consolidated` basis).
- Consolidated and standalone remain strictly separated (`1,164.66` p. 338 vs standalone `other dues` `1,001.75` p. 272).

### D. Akzo Nobel FY2026 (Regression Control)
- **100 / 100 rows preserved**, SHA-256 unchanged (`32f84b8fc26f6109dc34175ec4a4e91e99d4bb85cfe97900c5ec6ea6914656d8`).
- `ask("consolidated revenue", ["akzo-2026"])` → **`3,599.2000 INR crore`** (p. 93).

### Formula Coverage Delta (Read-Only Check)

| Basis | Metric | Before | After | Newly Resolved |
|---|---|---:|---:|---|
| Consolidated | `EBITDA` | 30 | **33** | `shalimar-2024`, `shalimar-2025`, `shalimar-2026` |
| Consolidated | `EBITDA margin` | 30 | **33** | `shalimar-2024`, `shalimar-2025`, `shalimar-2026` |
| Consolidated | `operating expenses` | 30 | **33** | `shalimar-2024`, `shalimar-2025`, `shalimar-2026` |
| Consolidated | `debt to equity` | 21 | **22** | `asian-2023` |
| Consolidated | `payables` | 23 | **24** | `nerolac-2026` |
| Standalone | `EBITDA` | 32 | **35** | `shalimar-2024`, `shalimar-2025`, `shalimar-2026` |
| Standalone | `EBITDA margin` | 32 | **35** | `shalimar-2024`, `shalimar-2025`, `shalimar-2026` |
| Standalone | `operating expenses` | 30 | **33** | `shalimar-2024`, `shalimar-2025`, `shalimar-2026` |

---

## 5. Regression Results

| Check | Result | Notes |
|---|---|---|
| `pytest -q` | **106 passed (15.02 s)** | All existing + gap-closure tests pass |
| Independent PDFium audit (all 35 facts files) | **3,450 / 3,450 checked, 0 issues** | Includes all 18 newly added rows |
| `scripts.refresh.changes()` | **`{}`** | Zero pending or mismatched hashes |
| `GET /api/reports` (FastAPI `TestClient`) | **35/35 available, 0 unavailable** | `tableRows` reflects 107/107/105/114/105 and `akzo-2026=100` |
| Targeted SSE `POST /api/ask` (5 refreshed targets) | **5/5 PASS** | Backward-compatible keys (`answer`, `results`, `sources`, `missing`, `kind`, `context`) |
| API 100-case regression (`development` n=80) | **80/80**, mean `19.50 ms`, p95 `53.43 ms` | `MRR=1.0`, `nDCG@3=1.0`, `citation_correctness=0.96296`, `citation_completeness=1.0`, `abstention=1.0` |
| API 100-case regression (`heldout` n=20) | **20/20**, mean `17.97 ms`, p95 `29.04 ms` | `MRR=1.0`, `nDCG@3=0.97052`, `citation_correctness=1.0`, `citation_completeness=1.0`, `abstention=1.0` |
| Narrative evaluations (local) | **27/28** | FY2026 gold `14/14`, FY2025 blind `6/7`, FY2024 final `7/7` |
| Unaffected controls | **30/30 facts + 210/210 protected files** | Exact SHA-256 match vs backup manifest |

---

## 6. Remaining Limitations

| Item | Classification | Detail |
|---|---|---|
| Shalimar FY2024–FY2026 `depreciation`, `EBITDA`, `EBITDA margin`, `operating expenses` | **Fixed** | Materialised and verified against PDFium and active `ask()` / `/api/ask` |
| Asian Paints FY2023 consolidated `non-current borrowings` & `debt to equity` | **Fixed** | Materialised and verified (`0.0591 x`, p. 189) |
| Kansai Nerolac FY2026 wrapped `other dues` & consolidated `payables` | **Fixed** | Materialised and verified (`₹1,164.66 crore`, p. 338); standalone `other dues` (`1,001.75`, p. 272) separated |
| Kansai Nerolac FY2026 standalone `payables` (`micro dues`) | **Not fixed** | Standalone `micro dues` row still absent; requires separate PDF layout inspection |
| 8 additional filings with wrapped `other dues` (`asian-2024..2025`, `nerolac-2022..2025`, `sirca-2025..2026`) | **Not fixed** | Intentionally deferred to avoid modifying out-of-scope records in this targeted refresh |
| `shalimar-2022` consolidated `equity` & `indigo-2025` p. 7 narrative miss | **Not fixed** | Carried over from gap-closure report |
| Live Gemini API calls & running PID 18428/7780 manual UI click-through | **Not tested** | Quota preserved; FastAPI `TestClient` verified all endpoints; note that existing server processes on `127.0.0.1:8000` / `3000` invalidate `catalog.json` / `facts/*.json` caches automatically via `mtime_ns` and `ledger_hash`, though a clean restart is recommended if they started before commit `d78fee2` |
| Committed `evaluation/coverage.json` / `evaluation/page_audit.json` | **Not updated** | Left unchanged to preserve historical baseline artifacts; read-only delta documented above |

---

## 7. Rollback Instructions

To restore the exact pre-refresh production state from the verified backup:

```powershell
$backup = "D:\Projects\Fintech\backup\refresh-20261227-095625"
Copy-Item "$backup\catalog.json" "D:\Projects\Fintech\data\paints\catalog.json" -Force
Copy-Item "$backup\facts\*.json" "D:\Projects\Fintech\data\paints\facts\" -Force

# Verify restored SHA-256 checksums against manifest.json
.\.venv\Scripts\python.exe -c "
import json
from pathlib import Path
from finrag.paints import BASE, digest
m = json.loads(Path(r'$backup\manifest.json').read_text(encoding='utf8'))
for rel, info in m['backed_up'].items():
    assert digest(BASE / rel) == info['sha256'], rel
print('Verified', len(m['backed_up']), 'restored files.')
"
```

After rollback, `.\.venv\Scripts\python.exe -m scripts.refresh` should report `Pending {}` and `shalimar-2024/2025/2026`, `asian-2023`, and `nerolac-2026` will return to their pre-refresh row counts (`103/103/101/112/101`).
