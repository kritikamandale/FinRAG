# FinRAG Deployment Guide — Vercel Hobby + Google Cloud Run

**Target topology:** **Vercel Hobby (Next.js frontend)** + **Google Cloud Run (FastAPI backend, `api` Docker target)**  
**Target budget:** ₹0/month portfolio setup (**NOT guaranteed** — see Section 9 for exact free-tier limits and every possible charge).  
**Important:** Neither cloud resource creation, billing enablement, nor deployment has been executed automatically.

---

## 1. Architecture & Why Cloud Run (Not Vercel Serverless)

The FastAPI backend requires:
- Native Python wheels (`faiss-cpu`, `pymupdf`, `onnxruntime`, `numpy`).
- **660.49 MB** `data/paints/` (35 PDFs = 521.71 MB, `text/` = 32.43 MB, `chunks/` = 33.85 MB, `embeddings/` = 35.32 MB, `indexes/` = 35.32 MB, `facts/` = 1.81 MB, `catalog.json` = 38.7 KB).
- **55.87 MB** `models/` (`model_quantized.onnx` 32.44 MB, `tokenizer.json` 0.68 MB, `reranker/` 22.75 MB).
- Single-process in-memory sessions, rate limits, and `BoundedSemaphore(6)` (`finrag/access.py`).
- SSE streaming (`POST /api/ask`).

Keep the existing `Dockerfile` `api` target unchanged (code + `scripts/` + `evaluation/results.json` + `requirements.lock`; **never** embed `.env` or `data/accounts/`).

---

## 2. Measured Peak Memory & Resource Sizing

Measured locally on Python 3.12 with `psutil` (`peak_wset`), **not** just cached RSS:

| Workload Stage | RSS | Peak Working Set (`peak_wset`) |
|---|---:|---:|
| Startup (imports only) | 132.4 MB | 132.4 MB |
| After 1 narrative query (BGE ONNX loaded) | 198.2 MB | 202.7 MB |
| After 7-company comparison | 209.3 MB | 215.4 MB |
| All 35 FAISS/chunk stores + 12 `text/*.json` lookup caches | 318.5 MB | 321.8 MB |
| Reading largest PDF (`49.2 MB` buffer) | 367.7 MB | 367.7 MB |
| 6 concurrent requests (`FINRAG_RANKING=baseline`) | 322.6 MB | **367.7 MB** |
| 6 concurrent requests (`FINRAG_RANKING=neural`, MiniLM ONNX) | 646.6 MB | **646.9 MB** |

### Recommended Cloud Run Settings
- **Region:** **`asia-south1` (Mumbai)** — optimal latency for Indian users and **Tier 1** Cloud Run compute pricing. *(See Section 9 for network egress caveat vs `us-central1`.)*
- **CPU:** **`1 vCPU`** (CPU allocated only during requests — default request-based billing).
- **Memory:**
  - **`1 GiB` RAM** when using default `FINRAG_RANKING=baseline` or `fusion` (`367.7 MB` measured peak leaves headroom for Linux/Uvicorn/HTTP overhead and stretches the 360,000 GiB-s/mo free tier 2× further).
  - **`2 GiB` RAM** if enabling `FINRAG_RANKING=neural` (`646.9 MB` peak leaves insufficient safety margin on 1 GiB under concurrency).
- **Min instances:** **`0`** (scale to zero when idle).
- **Max instances:** **`2`** (strict portfolio cap; `1` is even stricter for single-user consistency — note `min=0, max=1` guarantees single-instance in-memory session consistency at the cost of occasional queueing when cold or serving >6 requests, while `max=2` allows brief failover/overlap but splits in-memory sessions across instances). **Recommended for auth consistency on a portfolio app: `--max-instances=1`.**
- **Concurrency:** **`6`** (matches `BoundedSemaphore(6)` in `finrag/access.py` — prevents extra queued requests from hitting unnecessary `503` inside a container).
- **Workers:** **Exactly `1`** (preserved in `Dockerfile` `CMD` — required for in-memory `sessions`, `windows`, and `capacity`).
- **Port:** Uses Cloud Run's platform-injected `$PORT` (`sh -c "exec python -m uvicorn finrag.api:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --no-proxy-headers"`).
- **Request timeout:** **`60s`** (Local answers take ~20–65 ms; Gemini `request_timeout=25s` with 1 retry; frontend aborts at `45s`; Vercel proxied requests have a `120s` ceiling).
- **Health check:** Startup / liveness HTTP probe on **`GET /health`** (returns `200 {"status":"ok"}`, unauthenticated, protected by `TrustedHostMiddleware`).

---

## 3. Asset Packaging & `data/accounts/` Investigation

### A. Read-only confirmation
Static scan across `finrag/{api,access,research,provider,ranking,telemetry}.py` confirmed **zero runtime HTTP filesystem writes**. Only the offline CLI `access.issue()` writes to `data/accounts/`. Therefore `data/paints`, `models`, and `data/accounts` are all safely **read-only** at runtime.

### B. `data/paints/` (660.49 MB) & `models/` (55.87 MB) — Image vs Volume Trade-off
- **Total read-only assets:** **`716.36 MB`**.
- **Artifact Registry free tier limit:** **`0.5 GB` (`500 MB`) per month** per billing account.
- **Implication:** Baking `data/paints` + `models` into the Docker image produces an image well over `1.1–1.3 GB` compressed (base Python + `faiss-cpu`/`pymupdf`/`onnxruntime` + 716 MB assets), which **exceeds Artifact Registry's 0.5 GB free tier** (~$0.10/GiB-month overage for storage beyond 0.5 GB — small, **not ₹0**).
- **Options:**
  1. **Recommended (keeps image lean):** Keep `.dockerignore` excluding `data/` and `models/` and mount `data/paints` and `models` as **read-only Cloud Run GCS FUSE volumes** (requires a private GCS bucket; note Cloud Storage's 5 GB Always Free tier applies only to `us-central1`/`us-east1`/`us-west1`, **not** `asia-south1`, so storing ~0.72 GB in `asia-south1` costs ~$0.015–$0.02/month — still verify exact regional SKU).
  2. **Simpler (self-contained, single image):** Temporarily allow `data/paints/` and `models/` in a private Artifact Registry build (**never** `data/accounts/` or `.env`!) and set a cleanup policy keeping only **1 latest image tag**. Cost: roughly ~$0.07–$0.10/month overage beyond the 0.5 GB free tier.

*(This repository leaves `.dockerignore` clean — excluding `data/`, `models/`, and `**/.env*` — so no oversized or sensitive image is ever built accidentally.)*

### C. `data/accounts/` — Authentication & Secret Handling
- Current local state: **1 account file** (`data/accounts/<sha256(username)>.json`, 75 bytes, JSON `{"key": "<sha256(access_key)>"}`).
- **Can it be safely packaged inside the Docker image?** **NO.** Even though it stores SHA-256 digests rather than plaintext keys, embedding account digests inside a container image violates credential hygiene and risks offline guessing if an image leaks.
- **Does it need mutable persistent disk?** **NO.** Runtime HTTP routes only **read** it.
- **Recommended zero-code solution:** Store the exact JSON file in **Google Secret Manager** (free tier: **6 active secret versions/month**) and mount it read-only directly at the exact filename expected by `finrag/access.py`:
  ```text
  /app/data/accounts/<sha256(username)>.json  ←  Secret Manager secret (finrag-account-file:latest)
  ```
- **Session caveat:** Active login cookies (`access.sessions`) live in memory and clear whenever Cloud Run scales down to `0` instances or restarts — users simply sign in again with the same key (acceptable for a portfolio app). Do not run multiple concurrent instances if you want uninterrupted sessions.

---

## 4. Environment Variables

### Backend (Google Cloud Run)

| Variable | Required | Storage | Value / Example |
|---|---|---|---|
| `FINRAG_ALLOWED_HOSTS` | **Yes** | Plain env var | Exact Cloud Run hostname, e.g. `finrag-api-<hash>-el.a.run.app` (comma-separated if custom domain added; `*` is ignored) |
| `FINRAG_SECURE_COOKIE` | **Yes** | Plain env var | `1` |
| `FINRAG_RANKING` | Optional | Plain env var | `baseline` (default, fits 1 GiB) or `fusion` (`neural` requires 2 GiB) |
| `PORT` | Auto | Cloud Run-injected | `8080` (do not set manually in Cloud Run) |
| `GEMINI_MODEL` | Optional | Plain env var | `gemini-3.1-flash-lite` (required only if enabling Gemini cloud mode) |
| `GEMINI_API_KEY` | Optional | **Secret Manager** | Mount via `--set-secrets=GEMINI_API_KEY=gemini-api-key:latest` (**never** in Dockerfile) |
| Account file | **Yes** | **Secret Manager file** | `--set-secrets=/app/data/accounts/<sha256>.json=finrag-account-file:latest` |

### Frontend (Vercel Hobby — Server-Only)

| Variable | Required | Secret | Value |
|---|---|---|---|
| `FINRAG_API_URL` | **Yes** | No (server-only) | `https://<your-cloud-run-service>.a.run.app` (origin only, no path/trailing slash) |

No `NEXT_PUBLIC_*` variables are used. Do **not** set `FINRAG_CONTAINER` or `FINRAG_TEST_BUILD` on Vercel.

---

## 5. Exact Cloud Run Commands (Reference Only — Do Not Run Until Ready)

Replace `<PROJECT_ID>`, `<ACCOUNT_HASH>`, and `<CLOUD_RUN_HOST>` with your values.

```bash
# 1. Authenticate & configure project (manual, incurs billing account check)
gcloud config set project <PROJECT_ID>
export REGION=asia-south1

# 2. Enable only required APIs
gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com

# 3. Create Artifact Registry repo (private)
gcloud artifacts repositories create finrag \
  --repository-format=docker \
  --location=$REGION \
  --description="FinRAG API private images"

# 4. Create secrets in Secret Manager (never pass values in shell history or Dockerfiles)
# Upload your existing local account file: data/accounts/<ACCOUNT_HASH>.json
gcloud secrets create finrag-account-file --replication-policy=automatic
gcloud secrets versions add finrag-account-file --data-file="data/accounts/<ACCOUNT_HASH>.json"

# Optional Gemini key (skip if running Local-only mode)
gcloud secrets create gemini-api-key --replication-policy=automatic
# Pipe key safely without echoing: printf '%s' "$GEMINI_API_KEY" | gcloud secrets versions add gemini-api-key --data-file=-

# 5. Build ONLY the existing `api` Docker target (lean image — mount data/paints & models via GCS or configure private asset build)
gcloud builds submit \
  --tag "$REGION-docker.pkg.dev/<PROJECT_ID>/finrag/api:v1" \
  --target api .

# 6. Deploy Cloud Run service (scale-to-zero, max 1 instance for session consistency, 1 GiB baseline, 60s timeout)
gcloud run deploy finrag-api \
  --image "$REGION-docker.pkg.dev/<PROJECT_ID>/finrag/api:v1" \
  --region "$REGION" \
  --platform managed \
  --allow-unauthenticated \
  --cpu 1 \
  --memory 1Gi \
  --concurrency 6 \
  --min-instances 0 \
  --max-instances 1 \
  --timeout 60 \
  --set-env-vars="FINRAG_SECURE_COOKIE=1,FINRAG_RANKING=baseline,FINRAG_ALLOWED_HOSTS=<CLOUD_RUN_HOST>" \
  --set-secrets="/app/data/accounts/<ACCOUNT_HASH>.json=finrag-account-file:latest,GEMINI_API_KEY=gemini-api-key:latest" \
  --add-volume="name=paints,type=cloud-storage,bucket=<PAINTS_BUCKET>,readonly=true" \
  --add-volume-mount="volume=paints,mount-path=/app/data/paints" \
  --add-volume="name=models,type=cloud-storage,bucket=<MODELS_BUCKET>,readonly=true" \
  --add-volume-mount="volume=models,mount-path=/app/models"
```

*(Note on `--allow-unauthenticated`: Cloud Run's IAM layer allows Vercel's rewrite proxy to reach the container while FinRAG's own `access.Guard` enforces session authentication on every route except `GET /health` and `POST /api/session`.)*

*(Set `FINRAG_ALLOWED_HOSTS` after the first deploy outputs the service URL, using `gcloud run services update finrag-api --region asia-south1 --update-env-vars FINRAG_ALLOWED_HOSTS=<host>`.)*

*(Remember: `finrag-api` runs `uvicorn` with `1` worker; `GET /health` is the HTTP probe endpoint. If using `GEMINI_API_KEY`, also add `GEMINI_MODEL=gemini-3.1-flash-lite` to `--set-env-vars`.)*

---

## 6. Vercel Hobby Setup

1. Import the Git repository in Vercel.
2. **Root Directory:** `frontend`
3. **Framework Preset:** `Next.js`
4. **Node.js Version:** `22.x`
5. **Install Command:** `npm ci`
6. **Build Command:** `npm run build`
7. **Environment Variable (Production & Preview):** `FINRAG_API_URL = https://<CLOUD_RUN_HOST>` (no trailing slash, no `/api`).
8. **Hobby plan note:** Personal/non-commercial use only; proxies `/api/:path*` same-origin so `HttpOnly; SameSite=Strict; Secure` cookies work without CORS changes.
9. **SSE streaming headers verified locally:** `Content-Type: text/event-stream; charset=utf-8`, `Cache-Control: no-store, no-transform` (prevents compression buffering), `X-Accel-Buffering: no`. Still verify chunk streaming and `Content-Length` forwarding on the first live Vercel deploy!

---

## 7. Validation Status (Local — Docker Not Installed)

| Check | Status | Result |
|---|---|---|
| `docker build --target api` | **BLOCKED** | Docker / Docker Desktop / Podman not installed on this Windows host; run on a machine with Docker or via Cloud Build |
| Container startup | **BLOCKED** | Depends on Docker above |
| Live Uvicorn Cloud Run simulation (`PORT=8110`, `FINRAG_ALLOWED_HOSTS`, `FINRAG_SECURE_COOKIE=1`, `--no-access-log --no-proxy-headers`) | **PASS** | `/health` loopback `200`, Cloud Run `Host` `200`, rogue `Host` `400` |
| Auth guard & cookie flags | **PASS** | `/api/reports` signed-out `401`, `/api/ask` without `X-Finrag` `403`, `Set-Cookie` has `HttpOnly + SameSite=Strict + Secure` |
| Authenticated `/api/reports` | **PASS** | `35/35` available, `0` unavailable |
| Live TCP SSE streaming test | **PASS** | `text/event-stream`, `no-store, no-transform`, `X-Accel-Buffering: no`, `['event: status', 'event: answer']` |
| Financial query regressions & PDFium citation | **PASS** | `shalimar-2026` EBITDA (`-20.4800`, p. 190 verified via PDFium), `asian-2023` D/E (`0.0591 x`), `nerolac-2026` payables (`1,164.6600`), `akzo-2026` revenue (`3,599.2000`) |
| `pytest -q` | **PASS** | `108 passed in 16.86s` (after `no-transform` SSE header update) |
| Frontend production build (`FINRAG_API_URL=https://finrag-api-example.a.run.app`) | **PASS** | Compiled in `1.54s`; TypeScript clean in `2.6s` |

---

## 8. Post-Deployment Smoke Tests & Rollback

### Smoke Tests
1. `curl -i https://<CLOUD_RUN_HOST>/health` → `200 {"status":"ok"}`.
2. `curl -i https://<CLOUD_RUN_HOST>/api/reports` → `401`.
3. `curl -i -H "Host: evil.example.org" https://<CLOUD_RUN_HOST>/health` → `400`.
4. Open `https://<vercel-app>.vercel.app`, confirm sign-in screen loads with zero console errors.
5. Sign in; confirm `35` reports load and `Set-Cookie` includes `HttpOnly; SameSite=Strict; Secure`.
6. Run `shalimar-2026` standalone EBITDA (`-18.5500 INR crore`, p. 123), `asian-2023` D/E (`0.0591 x`, p. 189), `nerolac-2026` payables (`1,164.6600 INR crore`, p. 338), and one narrative query (`What risks were disclosed?`).
7. Open a PDF citation link (`/api/reports/asian-2026/pdf#page=...`) — verify sandboxed PDF opens.
8. Confirm sign-out invalidates the session (`401` on `/api/reports`).

### Rollback Instructions
- **Cloud Run:**
  ```bash
  gcloud run revisions list --service finrag-api --region asia-south1
  gcloud run services update-traffic finrag-api --region asia-south1 --to-revisions <PREVIOUS_REVISION>=100
  ```
- **Vercel:** Project → Deployments → previous deployment → **Promote to Production**.
- **Emergency stop (halt all charges immediately):**
  ```bash
  gcloud run services delete finrag-api --region asia-south1
  ```

---

## 9. Cost-Control Checklist, Free-Tier Limits & Honest Billing Risks

**₹0/month is NOT guaranteed.** Google Cloud requires an active billing account for Cloud Run, and the following components can trigger small charges even on a portfolio app:

| Component | Free-Tier Allowance | Possible Charge / Risk for FinRAG |
|---|---|---|
| **Cloud Run compute** | 180,000 vCPU-s, 360,000 GiB-s, 2M req/mo (offset at Tier 1 baseline rates) | Idle with `min-instances=0` costs ₹0; heavy crawling or high-traffic bursts could exceed allowance |
| **Artifact Registry** | **0.5 GB (500 MB)** storage/mo per billing account | Lean image + Python deps (`faiss-cpu`, `pymupdf`, `onnxruntime`, `pillow`, `numpy`, `langchain-*`) may approach or exceed **0.5 GB**; baking 716 MB assets **definitely exceeds** 0.5 GB (~$0.10/GiB-month overage). Keep **only 1 image tag** with a cleanup policy! |
| **Cloud Storage (`asia-south1`)** | 5 GB Always Free applies to **US regions** (`us-central1`/`us-east1`/`us-west1`), **NOT** `asia-south1` | Mounting 716 MB in `asia-south1` incurs small storage + Class A/B read ops fees (pennies/month). Moving buckets to `us-central1` increases cold-start/read latency across oceans and can trigger cross-region egress charges. |
| **Network Egress** | Cloud Run 1 GB/mo free egress applies from **North America** (Standard Tier offers 200 GiB/mo free on eligible traffic; verify current billing SKU) | **Biggest risk:** Serving full annual report PDFs (up to **49.2 MB** each!) through `/api/reports/{key}/pdf` in `asia-south1` can generate significant egress if shared publicly or scraped! |
| **Cloud Build** | 2,500 build-min/mo (`e2-standard-2`) | Safe for occasional manual deploys |
| **Secret Manager** | 6 active secret versions/mo | 2 secrets (`finrag-account-file`, `gemini-api-key`) fit well within free tier if old versions are destroyed |
| **Cloud Logging** | 50 GiB/mo free | `--no-access-log` keeps logs minimal |
| **Gemini API** | Account-tier dependent | Keep `GEMINI_API_KEY` unset for guaranteed ₹0 LLM cost, or keep existing 10/min & 100/day app caps |
| **Vercel Hobby** | Free for personal/non-commercial projects | Commercial use prohibited; bandwidth/proxy limits apply |

### Cost-Control Checklist (Configure Before Deploying)
- [ ] Create a **GCP Billing Budget Alert** at **₹50**, **₹100**, and **₹500** (email notifications at 50%, 90%, 100% — note alerts notify, they do NOT auto-stop spending unless wired to a Pub/Sub kill switch).
- [ ] Keep `--min-instances=0`, `--max-instances=1`, `--cpu=1`, `--memory=1Gi`, `--concurrency=6`.
- [ ] Add an **Artifact Registry cleanup policy** to auto-delete untagged/old image digests (keep max 1–2 versions).
- [ ] Verify whether **Standard** vs **Premium** network tier is enabled; restrict sharing of direct PDF links to signed-in beta testers.
- [ ] Destroy old Secret Manager versions whenever rotating keys so total active versions stay ≤ 6.
- [ ] Consider leaving `GEMINI_API_KEY` unset in the first beta deploy until you verify Cloud Run billing stays at ₹0.
- [ ] Remember: **never** disable `access.Guard` authentication on a publicly reachable Cloud Run URL (prevents bot-driven egress/PDF scraping and Gemini quota abuse!).
