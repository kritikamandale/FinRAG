# Failure handling and recovery

> Historical baseline before the approved changes. Read the [Phase 8 implementation, retest and remaining risks](PHASE8_COMPARISON.md) for current status.

[Raw observations](independent/operations.json) came from an in-process FastAPI test client, a temporary upload directory and disposable copies of financial facts. [Reproduce](independent/operations.py) from the project root with `python -B -m evaluation.independent.operations`. The recovery-only option `--recovery` appends to a prior workload record. It was used after correcting Decimal serialization in the test recorder.

| Condition | Observed behavior | Assessment |
|---|---|---|
| Unknown issuers and years | Local declined all six requests, Q72–77. | Pass for these reports. |
| Missing measure | Local declined Q80 but substituted company totals for Q78 and Q79. | High. Bind denominators and reject unknown qualifiers before retrieving a total. |
| Indeterminate or ambiguous | Local declined Q66, Q67 and Q69. Q68, Q70 and Q71 returned unrelated extracts. | High. Require a clear measure, time scope and answerable intent. |
| Unparseable PDF | 422 with guidance to choose an unlocked searchable document. | Safe refusal on one invalid sample. |
| Incomplete table | Removing the required cash fact produced no value. | Safe refusal. |
| Conflicting evidence | Two distinct values for the same fact triggered a conflict and no value. | Safe refusal. Explain the conflict to users. |
| EUR combined with USD | Both inputs retrieved, no result and empty internal reason. | Safe calculation guard. Add an explicit currency message. |
| Zero denominator | Current ratio returned no value. | Safe refusal. |
| Equivalent scales | Denominator represented in thousands instead of millions returned the same 1.03 ratio. | One internal normalization check passed. |
| Timeout and unavailable provider | Mock timeout and 503 both returned a failure event advising retry or Local. | One application call each. No answer emitted. |
| Rate limit | Mock 429 returned a specific failure advising retry later or Local. | One application call. No quota enforcement in API. |
| Unreadable snapshot | Failure attributed to question length or model configuration. | High. Wrong remediation. |
| Missing snapshot | HTTP 200 with neither terminal answer nor failure in TestClient with server exceptions suppressed. | High. Verify snapshot before opening SSE and send a terminal failure on load errors. |
| Duplicate uploads | One initial upload and two concurrent repeats shared one ID, one build and three 201 responses. | Single-process reuse only. Test cross-worker coordination and interrupted writes before scaling. |

The archive fixtures fail before FAISS construction. These checks do not simulate native memory faults. The provider stub replaces the chat client and counts calls above the SDK. This cannot establish the number of network transmissions or upstream charges. The configured timeout is 60 seconds and the client sets retries to 1. Do not automatically retry unknown completion states. Add request correlation, bounded retries for known-safe transient failures and idempotent upload state.

See [independent results](INDEPENDENT_BENCHMARK_REPORT.md) for the live provider outcomes. The local workload does not prove durability, multi-worker safety or recovery after a crash. No production behavior changed.
