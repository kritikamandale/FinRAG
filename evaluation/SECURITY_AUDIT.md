# Security review for a shared release

> Historical baseline before the approved changes. Read the [Phase 8 implementation, retest and remaining risks](PHASE8_COMPARISON.md) for current status.

**Critical release blocker.** A trusted single operator is the only assessed usage boundary. Browser users who can reach the application share the same document catalog. Keep private filings out of this build.

| Severity | Observed behavior | Release condition |
|---|---|---|
| Critical | In finrag/api.py the list, PDF and question endpoints resolve global IDs without an identity or owner. The digest identifies identical content across uploads. | Authenticate users, authorize every read and write, isolate storage and caches, test with two owners and enforce retention and deletion. |
| High | X-Finrag is a constant. TrustedHost accepts loopback and testserver. Next rewrites /api to loopback. No permissive CORS middleware was found. The proxy can still make a shared frontend a shared API. | Restrict ingress, require an authenticated session, validate origins for browser writes and restrict cloud access by identity. |
| High | No application rate, cost or storage quotas. The comparison list is capped at three extra reports, question at 900 characters. No report identifier length bound beyond lookup. | Bound body and ID sizes at ingress, cap per-user work and usage, apply deadlines and backpressure. |
| High | Multipart parsing precedes the 25 MiB check. The handler checks PDF prefix, encryption and 250 pages. Native parsing, extraction and embedding share the API process. | Isolate parsing in a resource-limited worker, reject excessive decoding costs, quarantine files and separate document serving from the application origin. |
| High | UI defaults to Gemini for a configured public selection. Uploads initially select Local. Server accepts cloud requests for uploads. | Require data classification and explicit server-side permission for cloud egress. |
| High | Uploaded and demo answers may contain generated claims. Token membership and source IDs cannot prove semantic support. | Restrict uploads to local use until source and scope validation are tested. |

## Evidence boundary

In finrag/provider.py and narrative.py prompts instruct the model to treat evidence as untrusted or ignore embedded instructions. Payloads are serialized as JSON. No document-driven tool execution was identified. The public financial path requires exact IDs and signed values. The public narrative path selects IDs and page numbers, then renders extracts. These controls restrict text generation. They do not prove correct relevance, completeness or resistance to prompt injection. A document can still influence which passage is selected. The generic path in answers.py permits more model-authored text. Require controlled benign instruction-isolation regression cases and independent review before releasing that path.

The upload destination is constructed from a server-generated hash. Original filenames supply a display title. PDF reads use catalog lookup. No direct client-supplied filesystem path was found in these HTTP handlers. Metadata and archive files must remain trusted. Restrict filesystem access and validate snapshots at load.

## Secrets and logging

The backend loads local environment settings. Git exclusions cover .env and .env.local, local data and models. The application reads the Gemini key on the server. The catalog returns the configured model name. An aggregate pattern scan in [verify.py](independent/verify.py) found no Google-style keys, common sk tokens or PEM private-key headers in the selected source, examples of configuration, and evaluation text files. No actual environment values were emitted. The scan excludes real environment files, history, dependencies, binaries, build caches and external logs. It cannot certify secret absence.

Provider errors are mapped to controlled messages. LangSmith tracing is disabled around chain calls. Unhandled parser or archive failures may still surface in server diagnostics. Confirm log redaction and access controls at ingress, server and provider. Keep only request IDs, timings, route, counts and coarse failure codes. Do not log prompts, headers or passages.

This was a code review with local benign failure checks. No hostile documents, external probing, third-party dependency certification or adversarial testing. No security fixes were applied.
