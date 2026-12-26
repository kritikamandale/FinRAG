# FinRAG production readiness · initial inspection

> Historical baseline before the approved changes. Read the [Phase 8 implementation, retest and remaining risks](PHASE8_COMPARISON.md) for current status.

**Release decision — hold public and shared deployment.** Restrict the current build to a trusted operator on loopback with public or approved documents. There is no verified public deployment in scope. Critical items apply to a proposed shared deployment.

## Evidence and scope

Inspected the Python package and CLI, FastAPI endpoints, Next.js client and rewrite settings, launcher, ingestion and evaluation scripts, tests, dependency manifests, environment variable usage and local data inventory. The runtime catalog returned 10 issuers, 30 public annual reports, 3,470 pages, 13,798 search records, 292 parent tables and 4,227 table rows. All 30 distinct PDFs match expanded-library.json and all 30 NPZ archives match data/lc-before.json. The sample and uploads are excluded. Source files were already untracked. Keep secrets and local data out of version control.

Next.js calls REST and SSE through a loopback proxy. FastAPI resolves catalog IDs, caches five reports and a shared ONNX encoder. LCEL scopes the request. Statement retrieval validates planned company, column, unit and period before Decimal arithmetic. For audited filings, narrative retrieval ranks sentence evidence with lexical and BGE/FAISS features. Gemini selects IDs with amounts or pages. The server emits linked source text. Demo and upload paths use a separate generic reader. The 50 financial and 30 narrative examples informed development.

## Priorities

| Severity | Finding and evidence | Required action |
|---|---|---|
| Critical | Shared deployment would expose a global upload catalog and PDF access without identity or owner checks. The fixed X-Finrag header is a request marker. | Enforce identity and report ownership for list, PDF, upload and ask before serving multiple users. |
| High | No per-user quota, rate limit, cloud spending limit or bounded work queue in api.py. The upload lock is process-local. | Add gateway quotas, admission control and deadlines for generation and ingestion. |
| High | PDF parsing runs in-process. Byte, page, encryption and signature checks do not bound decoding cost. Multipart data may spool before application checks. | Restrict inputs to trusted sources until parsing is isolated with memory, time and storage limits. |
| High | Query aliases and scope checks are finite. Page token membership alone cannot establish row identity. Generic uploads have weaker provenance. | Independently test issuer, period, column and signed-value binding. Fail closed for unresolved scope. |
| High | Broad accuracy confidence is not justified by curated regression suites. Narrative extracts verify origin but can miss the intended explanation. | Freeze new references before scoring. Require targeted independent sign-off for numerical and narrative use. |
| High | Broken archives, missing metadata and malformed catalog records have inconsistent failure paths. An SSE stream may fail after headers. | Preflight snapshot health and surface a safe per-report unavailable state. |
| High | Public cloud requests are enabled by default when configured. Uploads start local but there is no server policy separating upload data from cloud processing. | Enforce explicit data-class and egress policy on the server. |
| Medium | Decimal arithmetic checks division by zero, currency and scale. Business definitions, unsupported equity scopes and inconsistent fiscal ends still require review. | Document definitions and show substitutions, financial year and each source operand. |
| Medium | Atomic NPZ replacement and hash-based imports exist, but no verified backup rotation or restore drill. Index metadata is not a full runtime PDF integrity check. | Back up source files, manifests and sidecars. Test a clean restore and confirm hashes. |
| Medium | No request-level latency, citation quality, quota or failure monitoring. Provider timeout and evaluation retries differ from interactive behavior. | Introduce redacted IDs, metrics and retry budgets. Never log keys, question bodies or PDF text. |
| Medium | UI has loading, errors and evidence links, with no explicit request cancellation or per-request timeout. A six-minute proxy timeout exceeds the provider timeout. | Align deadlines, add cancellation and distinguish unavailable evidence from provider failures. |
| Low | The benchmark screen shows the historical Berkshire suite. Mobile selection tests do not constitute accessibility testing. | Keep scope visible and verify keyboard, focus and small-screen evidence navigation. |

## Plan and change boundary

Preserve the current application and evaluate a separate PDF-derived benchmark before considering fixes. Verify calculation provenance, bounded local workloads, recovery and security controls. Prioritize identity and access isolation, correct answer scope, graceful failure and workload limits. No production edits are authorized until the user approves. Read the companion benchmark, explainability, performance, security and reliability reports and release checklist before acting.

## Subsequent evidence

The [independent run](INDEPENDENT_BENCHMARK_REPORT.md) confirmed three high-priority problems. The parser reduced Q78 and Q79 to operating income and net income with no denominator. Q57 became a revenue lookup and Q59 became a percentage calculation despite both asking for explanations. Of 22 narrative questions with complete evidence in the top five, only 12 retained all required phrases. The [recovery tests](RELIABILITY_TEST_REPORT.md) also reproduced a missing terminal event when a snapshot was absent.

For approval, separate access and upload containment from financial intent handling, narrative evidence retention and SSE recovery. Retain the existing calculation path and immutable public snapshots. Require independent acceptance evidence for each change as described in the [release checklist](PRODUCTION_READINESS_CHECKLIST.md).
