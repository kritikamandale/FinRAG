# Phase 8 · paired evaluation and release status

**Use only in a controlled, single-process pilot with trusted documents.** The web service now requires a session. No shared deployment or live server replacement took place. All findings below apply to the source and isolated test build. Earlier assessment files describe the pre-change release.

## Same 80 questions

| Outcome | Local before | Local after | Gemini before | Gemini after |
|---|---:|---:|---:|---:|
| All correct | 59/80 | **74/80** | 58/80 | **73/80** |
| Overall | 73.75% | **92.50%** | 72.50% | **91.25%** |
| Financial answers, signed numbers and inputs | 37/40 | 40/40 | 34/40 | 39/40 |
| Narrative full agreement | 12/25 | 19/25 | 11/25 | 19/25 |
| Correct refusal | 10/15 | 15/15 | 13/15 | 15/15 |
| Formula and result, ratios and aggregates | 10/10 | 10/10 | 9/10 | 10/10 |
| Requested monetary scale | 0/1 | 1/1 | 0/1 | 1/1 |
| Financial correct citations | 61/62 | 64/64 | 55/56 | 62/62 |
| Financial citation completeness | 61/64 | 64/64 | 55/64 | 62/64 |
| Narrative correct citations | 15/23 | 22/27 | 14/18 | 22/25 |
| Narrative citation completeness | 15/28 | 22/28 | 14/28 | 22/28 |
| Off-reference narrative claim proxy | 8/23 | 5/27 | 4/18 | 3/25 |
| Provider errors | — | — | 7/65 calls | 1/65 calls |

Both gained 15 correct outcomes, or 18.75 percentage points. No previously correct Local case regressed. Gemini fixed 16 cases and lost Q32 to a 504 provider error. Excluding the union of provider errors from both captures leaves 72 comparable cases, with Gemini scoring 57 before and 67 after. This sensitivity analysis supplements the full results. Availability varies and the provider change cannot be attributed solely to our code. Both runs used gemini-3.1-flash-lite. No failed case was replayed to raise scores.

This is now a **regression benchmark**. The earlier failures informed engineering, and there was an intermediate Local [trial](independent/phase8/trial/local-grades.json) before the final paired runs. No application code imports the answer key. The grader, runner, reference questions, source manifest and review script are byte-identical copies of the [original method](INDEPENDENT_BENCHMARK_REPORT.md). The direct chain benchmark excludes authentication, HTTP, snapshot loading and browser presentation. The workload suite separately covers the authenticated service. No inference about unseen companies, future filings or general production accuracy is justified.

## Retrieval

Both modes use the same retrieval logic. Precision@5 has five fixed slots. Context precision counts the actual number returned per question and assigns zero to empty sets. Recall counts unique expected cells or anchored passages. Each mean is macro-averaged over answerable questions.

| Measure | Financial before → after | Narrative before → after |
|---|---:|---:|
| Precision@5 | 30.5% → 32% | 22.4% → 23.2% |
| Recall@5 | 92.5% → 100% | 88% → 96% |
| MRR | .925 → 1 | .727 → .870 |
| Context Precision@Returned | 92.5% → 100% | 56% → 80% |
| Context recall | 92.5% → 100% | 52% → 78% |
| Full evidence at 5 | 37 → 40 | 22 → 24 |
| Full evidence in returned context | 37 → 40 | 12 → 19 |

All 64 required financial cells were retrieved without extras in the rerun. With 40 × 5 slots the fixed precision is therefore 32%. Financial figures are checked against signed source tokens, units, fiscal periods and currency. The [Local](independent/phase8/local-ledger.json) and [Gemini](independent/phase8/gemini-ledger.json) ledgers distinguish reference amounts, reported inputs, computed results and displayed responses. All 91 Local and 87 Gemini cited raw tokens or extracts were located on the cited pages. Genuine passages can still answer a different question.

The six remaining narrative misses are Q46 (R&D costs instead of overall operating costs), Q50 (related targeting language on another page), Q54 (only one part of a metaverse question), Q55 (pricing influences instead of its competitive position), Q59 (wrong operating segment) and Q62 (related insurance coverage language). Gemini declined Q55 and Q59. A human reviewer may give partial credit on Q50 and Q62. Q59 is especially consequential because a different segment moved in the opposite direction. Require original-page review and independent new filings before general release.

## Implementation and boundaries

- **Access** — server-issued high-entropy keys with stored digests, eight-hour HTTP-only SameSite sessions, logout and revocation checks. PDF, list, query, benchmark and upload endpoints share the guard. Account directories partition uploads and private snapshot paths. Legacy uploads are left in place without assigning them to a new owner. Cloud processing is restricted to public reports. The UI defaults to Local.
- **Limits** — bounded request size before multipart parsing, per-user 180 requests/minute, five uploads/minute, ten cloud requests/minute and 100 per rolling day. Six concurrent answer slots, one ingestion lock, 20 reports and a 512 MiB account limit. These are conservative operating defaults, not measured capacity or monetary billing guarantees. Enforcement and sessions are process-local and reset on restart.
- **Uploads** — PDF parsing and indexing run in a separate child with a restricted environment, watchdog of 210 seconds and sampled 1,536 MiB RSS threshold. Similar-length input batching restores original row order. Metadata is published last. Repeated identical content reuses the account's snapshot. This worker shares the OS account and filesystem. It does not provide a hardened sandbox, network isolation or a hard memory ceiling. Only admit trusted documents.
- **Answers** — denominator guards, expanded statement aliases, clarification for vague requests, more explicit narrative intent and direction, sentence scoring for causes, clause handling and table-noise penalties. Single monetary scale changes preserve the reported row. Cross-currency arithmetic is refused. Numeric substitutions live in presentation data, preserving the existing financial replay contract. LangChain, BGE, FAISS and the Decimal engine remain in use.
- **Recovery and monitoring** — PDF digest and metadata checks, terminal SSE failures for broken snapshots and controlled provider messages, 25-second provider timeout, browser deadline and cancellation, request IDs and redacted route, timing, outcome and status events. Browser cancellation stops waiting and cannot guarantee cancellation of an upstream billable request. No automatic app retries. The launcher suppresses default access logging. Server-side retention, centralized alerts, transport attempt counts and a restore drill remain operator work.

## Performance

| Measurement | Before | After |
|---|---:|---:|
| Local chain median / P95 ms | 1.37 / 98.65 | 6.00 / 262.46 |
| Local internal retrieval median / P95 ms | 0.22 / 118.93 | 1.06 / 372.52 |
| Gemini chain median / P95 ms | 1,024.92 / 27,532.97 | 957.78 / 4,942.42 |
| Gemini provider median / P95 ms | 1,189.28 / 60,036.59 | 952.84 / 5,272.59 |
| Usage with provider metadata | 14,647 tokens, 58 calls | 16,001 tokens, 64 calls |
| Warm repeated API median / P95 ms | 14.08 / 15.73 | 47.98 / 67.48 |
| Mixed serial API median / P95 ms | 28.11 / 108.05 | 27.33 / 83.19 |
| Mixed concurrent API median / P95 ms | 47.13 / 168.27 | 103.06 / 153.71 |

Provider tokens were 13,959 input and 2,042 output, with no usage assumed for the failed request. Local latency and concurrency results are mixed. The clock and hardware environment match the [original test](PERFORMANCE_TEST_REPORT.md), but machine load varied, including concurrent build and upload activity. The separate embedding probe rose from 4.25 to 19.67 ms median. No blanket speedup is claimed. Warmed report capacity increased from five to twelve. A final Local replay with the larger cache produced the same answers and cited record IDs on all 80 questions. The API workload uses a temporary account, one initial login outside the timing interval, updated source validation, and the same prompts and client counts.

All 24 concurrent requests passed. The four-thread test took 0.67 seconds in total. The process reached 238 MiB RSS and used 38.9% normalized CPU during that workload. The final 180-page Walmart ingestion succeeded in 200.1 seconds compared with 84.7 seconds originally. The API reached 258.6 MiB during ingestion and the worker tree reached 804.1 MiB. These peaks were sampled separately. Two subsequent concurrent uploads returned the same report with one total build. The 210-second watchdog leaves little margin. Plan for explicit timeout handling and off-host capacity testing.

The [first authenticated workload](independent/phase8/operations.json) hit the deadline while other tests were active. Two follow-up attempts produced one busy response and one successful ingestion. After length-based batching, an [intermediate test](independent/phase8/operations-launcher.json) succeeded in 128.5 seconds. Its direct-child memory counter measured the Windows launcher, so that measurement is unsuitable for worker memory. The final watchdog and test sampler include descendants. The tests do not isolate the causal effect of batching.

The recovery suite returned a terminal failure for both an absent and an unreadable index. Mock timeout, 503 and 429 each reached the provider stub once and returned controlled failures. Invalid PDFs returned 422. Incomplete facts, conflicting values, mixed currencies and a zero denominator produced no value. Equivalent-scale inputs produced the same 1.03 ratio. Cross-owner list, PDF and query denial, logout, key revocation, request size and cloud quotas, cloud restrictions and worker memory termination were covered by backend tests.

## Evidence and replay

[Paired rows](independent/phase8/comparison.csv) · [All answers and citations](independent/phase8/REVIEW.md) · [Local grades](independent/phase8/local-grades.json) · [Gemini grades](independent/phase8/gemini-grades.json) · [Final API workload](independent/phase8/operations-final.json) · [Earlier workload](independent/phase8/operations.json)

From the repository root use the project virtual environment. For an offline replay run the following commands.

~~~powershell
python -B -m evaluation.independent.phase8.score
python -B -m evaluation.independent.phase8.review
python -B -m evaluation.independent.phase8.compare
python -B -m evaluation.independent.verify
~~~

For fresh captures use a separate assessment copy without existing phase8 JSONL captures and execute `python -B -m evaluation.independent.phase8.run` followed by the same command with `--live` for provider mode. The latter sends public excerpts to Gemini and consumes quota. The API harness `python -B -m evaluation.independent.phase8.operations` refreshes the final workload record with temporary storage. The authentication setup in the API harness differs from the original unauthenticated run. The backend suite passed 69 tests with four opt-in Berkshire tests skipped. Lint, isolated Next production build and three authenticated Playwright journeys passed, including mobile layout and source links.

**Remaining release gates** — independent retest on new filings, segment-specific evidence and incomplete answer handling, container-level upload containment, shared quotas and persistent session controls before scaling, HTTPS with secure cookies, protected backups, monitoring export and tested recovery. No deployment, commit or push.
