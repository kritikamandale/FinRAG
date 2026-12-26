# Release gate

> Historical baseline before the approved changes. Read the [Phase 8 implementation, retest and remaining risks](PHASE8_COMPARISON.md) for current status.

**Hold shared release.** Limit demonstrations to one trusted operator on loopback, using public documents with human PDF verification. The following priorities apply to a proposed shared service.

## Verified in this assessment

- [x] Reconciled the public inventory and source and index digests with local manifests.
- [x] Froze a separate 80-question set and preserved the original development suites.
- [x] Captured independent answers, input ledgers, retrieval evidence, provider outcomes and individual failures.
- [x] Exercised the local API, four-client workloads, temporary ingestion, duplicate reuse and safe fault simulations.
- [x] Ran the existing backend and browser regression suites. Four backend tests were skipped.
- [x] Preserved the application code, calculation engine, original PDFs, indexes and UI.

## Approval required before production implementation

1. **Critical · access** — establish identity, per-owner authorization and tenant isolation. Test list, ask, PDF and upload with two accounts. Require zero cross-owner reads.
2. **High · containment** — enforce ingress limits, isolated parsing, explicit cloud policy, quotas and bounded queues. Test a budget exhaustion path with no extra upstream request.
3. **High · correctness** — preserve requested denominators and periods. Reject unknown scopes. Require an exact input for every reported value and no total substituted for a ratio. Verify all formulas and numeric substitutions.
4. **High · evidence** — test narrative route selection, rank and sentence retention independently. Require coverage of every clause or explicit partial refusal. Commission fresh, independently reviewed questions on unseen filings before making accuracy claims.
5. **High · availability** — preflight archive and sidecar health. Verify exactly one terminal SSE event on success, failure and interrupted provider calls. Validate SDK retry behavior with transport-level counts.
6. **Medium · capacity** — establish latency and cost targets with stakeholders, then repeat under sustained real-network load with multiple workers. Validate backup restoration and rolling deployment recovery.
7. **Medium · user experience and monitoring** — add cancellation, specific failure messages, privacy-safe request IDs, latency and outcome counters. Confirm accessibility, small-screen citation navigation, log redaction and incident procedures.

## Evidence

[Initial audit](PRODUCTION_READINESS_AUDIT.md) · [Benchmark](INDEPENDENT_BENCHMARK_REPORT.md) · [Financial trace](FINANCIAL_EXPLAINABILITY_AUDIT.md) · [Performance](PERFORMANCE_TEST_REPORT.md) · [Security](SECURITY_AUDIT.md) · [Reliability](RELIABILITY_TEST_REPORT.md)

Only assessment tools, evidence and documentation were added or updated. No production fixes, deployment or version-control operations that alter history were performed. This set is now diagnostic. Once used to tune fixes it must be treated as regression data.
