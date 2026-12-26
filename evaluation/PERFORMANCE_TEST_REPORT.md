# Workload observations

> Historical baseline before the approved changes. Read the [Phase 8 implementation, retest and remaining risks](PHASE8_COMPARISON.md) for current status.

**Decision — local interaction is feasible for these requests. Shared capacity is unverified.** A first-time 180-page upload took 84.66 seconds and reached 856.7 MiB process RSS. A single heavy upload can occupy the parser for much longer than a local answer. Cloud tail latency and unbounded request admission are release risks.

## Local API

[Harness](independent/operations.py) and [request samples](independent/operations.json). Windows 11 build 26300, 12 logical processors, Python 3.12.14, FastAPI 0.168.4, LangChain Core 1.9.6, Google GenAI integration 4.6.1, ONNX Runtime 1.32.0, FAISS CPU 1.16.1. Quantized BGE uses four intra-op threads. Process CPU is process CPU time divided by wall time and 12. RSS sampled every 50 ms with start and end snapshots, so short peaks can be missed. Rows share caches and memory in the order shown. Metrics reflect a working workstation with other processes and an independent provider run in progress.

| Workload | n | Median ms | P95 ms | Peak MiB | CPU % |
|---|---:|---:|---:|---:|---:|
| First local narrative request | 1 | 331.34 | — | 213.8 | 28.24 |
| BGE embed_query only | 20 | 4.25 | 6.03 | 214.0 | 32.73 |
| Same narrative request, warm | 20 | 14.08 | 15.73 | 214.1 | 32.73 |
| Cross-company and aggregate | 12 | 53.96 | 62.21 | 251.1 | 27.88 |
| Multi-year | 12 | 65.48 | 166.80 | 289.6 | 8.23 |
| Mixed single client | 24 | 28.11 | 108.05 | 335.9 | 35.04 |
| Same mix, four client threads | 24 | 47.13 | 168.27 | 348.6 | 44.45 |
| First temporary upload | 1 | 84,658.86 | — | 856.7 | 20.91 |
| Cached repeats, two threads | 2 | 49.97 | 53.43 | 853.1 | 43.46 |

All 93 local question responses had a terminal answer and passed the selected-case checks. The same eight prompts repeated three times took 0.959 s serially and 0.442 s with four workers. All 24 concurrent requests succeeded. Median and tail request time increased. These are short, deliberately answerable workloads within one ASGI process using FastAPI TestClient. There is no real network, browser rendering, user isolation, cold OS boot, endurance test or multi-worker contention in these measurements. P95 is nearest rank. One observation does not estimate a distribution.

Walmart 2024 was the largest page count among the eligible public library files checked. The 7,204,230-byte PDF produced 693 chunks and 14 tables in a temporary upload directory. Two repeats used the same ID and the build counter remained one. The original catalog and snapshots were untouched. The last two samples reflect process memory retained after ingestion. Isolate ingestion, cap queue depth and test multiple processes before setting capacity targets.

## Independent chain and cloud timings

| Stage | n | Median ms | P95 ms |
|---|---:|---:|---:|
| Local LCEL | 80 | 1.37 | 98.65 |
| Local internal retrieval | 73 | 0.22 | 118.93 |
| Local financial-question retrieval | 38 | 0.14 | 0.29 |
| Local narrative-question retrieval | 24 | 11.56 | 140.31 |
| Gemini enabled LCEL | 80 | 1,024.92 | 27,532.97 |
| Gemini enabled internal retrieval | 73 | 0.29 | 104.92 |
| Gemini provider calls | 65 | 1,189.28 | 60,036.59 |

The provider run used gemini-3.1-flash-lite. Fifteen questions required no model call. Seven errors in 65 calls represent 10.8% of invocations and 8.75% of all 80 application requests. The 58 responses with usage metadata reported 12,746 input and 1,901 output tokens, 14,647 total. Local had zero infrastructure errors. Incorrect answers and explicit refusals are scored separately in the benchmark. Different sample sizes explain why a stage P95 can exceed the overall P95.

Q35 returned a rate limit. The harness stopped, waited at least a minute and resumed at Q36 with 3.2 seconds of pacing after a call. No failed case was replayed. The pacing and cooldown are excluded from measured request latency. Q44 returned 504. Three other calls lasted approximately 60 seconds with unknown codes. Do not infer a precise network cause from elapsed time alone. No concurrent provider load test was performed.

The chain timer excludes catalog lookup and report loading. Retriever timing covers the internal LangChain retrieval method, including semantic ranking when applicable. It excludes question parsing and response assembly. A skipped retriever has no timing. Provider timing includes serialization, transport, SDK processing and response parsing, not pure model compute. The application usage log reports completed responses only. Missing usage is unknown, not zero cost. Captures contain one application-level invocation at most per case. SDK network attempts were not instrumented.

Run `python -B -m evaluation.independent.operations` in a separate assessment copy with the same data and dependencies. It refreshes the workload results. See the [benchmark method](INDEPENDENT_BENCHMARK_REPORT.md) for live replay and the [failure report](RELIABILITY_TEST_REPORT.md) for timeout and retry fixtures. Backend regression tests passed 60 with four opt-in Berkshire live tests skipped. Three Playwright checks passed against the running local site, including mobile selection and citation navigation. These tests complement the separate live holdout.
