# FinRAG retrieval audit

**Keep the current financial retrieval path.** Its first two positions contain every labeled target in this benchmark. A smaller context can reduce what Gemini sees. It cannot increase fixed Precision@5 with the existing labels.

## Scope and architecture

[The 50 questions](../questions.json) use 30 annual filings. All 50 reach the structured financial route. On a normal request, the API first resolves up to four user-selected reports. The [LangChain router](../../finrag/rag_chain.py) validates the selected metadata. The [financial planner](../../finrag/finance.py) maps aliases and formulas to required filing IDs, metrics and fiscal columns, then builds a pool from the statement sidecars. [StatementRetriever](../../finrag/retrievers.py) chooses the best lexicographic match across planned inputs, prioritizing filing, metric, fiscal-year distance and input order. Equal scores retain pool order. It returns at least five cells when available, or more for larger plans. Its ranking has no cosine confidence score.

The numerical path checks uniqueness in the full pool and validates signed inputs before Python calculation and citation rendering. Gemini selects IDs and copies signed amounts when enabled. An unavailable structured answer does not fall back to prose. The benchmark calls this route directly with known filings. It does not measure automatic company discovery.

For other single-report questions, ReportRetriever uses the existing 384-dimensional normalized BGE and FAISS search. It adds keyword overlap, consolidated versus parent scope, fiscal-column and related-page adjustments, interleaves query clauses and removes repeated page/text pairs after ranking. The financial benchmark never invokes this fallback.

## Why the scores differ

[The unchanged evaluator](../../scripts/evaluate.py) treats a hit as a match on **filing ID, physical PDF page, canonical metric and fiscal column year**. Exact signed value, currency and unit are checked separately for support. The first five candidate cells are scored, not five PDFs, prose chunks or citations.

- Recall@5 is matching positions divided by labeled cells for each answerable question.
- Precision@5 is matching positions divided by five even when the retriever returns fewer items.
- Metrics are averaged over 45 answerable questions. Q46–50 have empty relevance sets and are evaluated for abstention separately. Their 25 baseline candidates do not lower the reported precision.
- Q1–20 require one cell each. Q21–45 require two each. This yields 70 unique within-question targets across 225 slots. All 45 first positions and 25 second positions match. None at ranks three through five match. The resulting ceiling with distinct hits is (20 × 1 + 25 × 2) / (45 × 5) = **31.11%**. Recall@5 and MRR@5 are both 1.0.
- The scorer counts matching positions without deduplicating keys. Repeated relevant cells could produce inflated precision and recall above 100%. None occurred. A future evaluator should count unique matched keys and reject duplicate gold keys. This audit did not change the scorer.

All 70 references were matched to unique stored financial facts including sign, unit and currency. This is an internal consistency check, not fresh independent annotation of the PDFs. Retrieval and selection use only questions and scoped source records. Gold labels are used after retrieval.

## What filled the extra slots

The [ranked cell ledger](ranked-cells.csv) identifies the question, rank, selected reports, filing, page, original row label, fiscal column, normalized value and relevance for all 250 original candidates. “Other” means outside the gold set. It does not imply a false financial statement.

| Classification on answerable questions | Cells |
|---|---:|
| Requested evidence | 70 |
| Same metric, other fiscal column, excluding repeats below | 94 |
| Same company, metric, period, amount and unit repeated in another annual filing | 10 |
| Different metric in the requested fiscal column | 51 |

Of the 155 unmatched cells, 123 share a physical page with a target in the same PDF. Page-only scoring would overstate relevance. No candidate escaped the selected report IDs. No exact within-question key was duplicated. The ten repeated comparative disclosures are economically redundant while retaining distinct provenance. Q21, for example, asks for Apple FY2022 and FY2023 revenue. Rank four is the FY2022 comparative value printed in the FY2023 report. The benchmark gives credit for FY2022 in the FY2022 filing. Q1 returns two extra EPS years and two different metrics on the correct Apple page.

Q46, Q47, Q49 and Q50 request missing fiscal years. Q48 asks for Microsoft with Amazon selected. The normal answer guard rejects all five but the baseline cloud path still offers five nearby cells per question. An exact fiscal-column filter alone leaves one wrong-company candidate for Q48. Moving the existing company check ahead of context assembly avoids it.

## Controlled financial experiments

All arms used the original 50 questions, source fingerprints, statement parser, local answer validator, arithmetic and scoring function. The harness substitutes a retriever only inside its own process. No running API, existing trace, index or dataset is changed. Each variant starts from the same ranked list and never refills removed slots.

| Arm | Returned cells, all 50 | Precision@5 | Recall@5 | Relevant / returned¹ | Numeric | Citations² | Median ms | p95 ms | JSON bytes³ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 250 | 31.1% | 100.0% | 31.1% | 100.0% | 100.0% | 0.418 | 0.762 | 55,446 |
| dedup | 240 | 31.1% | 100.0% | 32.6% | 100.0% | 100.0% | 0.462 | 0.938 | 53,430 |
| rerank | 250 | 31.1% | 100.0% | 31.1% | 100.0% | 100.0% | 0.499 | 0.922 | 55,446 |
| top2 | 100 | 31.1% | 100.0% | 77.8% | 100.0% | 100.0% | 0.460 | 0.898 | 24,465 |
| exact | 71 | 31.1% | 100.0% | 100.0% | 100.0% | 100.0% | 0.459 | 0.877 | 18,306 |
| scoped | 70 | 31.1% | 100.0% | 100.0% | 100.0% | 100.0% | 0.502 | 0.869 | 18,044 |

¹ The supplemental ratio counts labeled cells divided by cells actually returned over 45 answerable questions. This changes the denominator and is **not Precision@5**. ² Citation correctness and completeness both passed in every local arm. ³ Bytes measure the serialized question and candidate JSON before prompt text, schema and network framing. They are not token counts or a cost estimate.

- **baseline** reproduces the exact candidate lists saved in the original Gemini run.
- **dedup** keeps the earliest occurrence of an issuer, year, metric, signed amount, currency and unit. It removes ten repeats. Independent filings can differ due to restatements, so retain provenance before considering such a merge.
- **rerank** keeps planned exact inputs first, then applies word overlap with the original row label. Reordering the same five cannot change set precision or recall.
- **top2** caps context at two. Cases requiring three inputs such as return on equity would be at risk. Do not deploy a universal cap.
- **exact** requires the planned document, metric and fiscal column. This categorical threshold is appropriate for the structured path. Similarity thresholds would apply only to the separate prose path.
- **scoped** adds the company's existing name check to exact filtering. It retains 70 cells across 45 answerable cases and returns none for five missing requests. This experiment filters after ranking, so it does not reduce the initial search work.

The local timings include query planning, LangChain retrieval, verification and calculation, excluding report loading, external API calls and scoring. One warmup pass was followed by 20 passes with shuffled arms and questions, giving 1,000 timings per arm. Measurements are machine specific.

Scoped filtering changed the median by +0.085 ms and reduced candidate JSON by 67.5%. It removed 72% of all returned cells and 68.9% of cells on answerable cases.

## Live Gemini check

| Metric | Original saved run | Scoped experiment |
|---|---:|---:|
| precision | 31.1% | 31.1% |
| recall | 100.0% | 100.0% |
| correct | 100.0% | 100.0% |
| numeric | 100.0% | 100.0% |
| calculation | 100.0% | 100.0% |
| citation | 100.0% | 100.0% |
| completeness | 100.0% | 100.0% |
| unsupported | 0.0% | 0.0% |
| unavailable | 100.0% | 100.0% |

The [saved baseline](../langchain-gemini.json) and [experimental traces](live.json) share the same model name, questions and input fingerprints. The experimental pipeline called Gemini for 45 cases. It abstained locally with no matching input for the remaining 5. Incorrect cases · none. Median successful cloud-inclusive duration was 1.08 s and p95 was 13.55 s. There were 4 retries. Durations exclude failed attempts, backoff and pacing. The baseline contains completion timestamps only. No end-to-end speedup or cost saving can be established.

## Semantic retrieval diagnostic

The [chunk ledger](semantic-chunks.csv) maps both five-result lists to financial cells using exact document, PDF page, printed row label, year header and raw amount. The hybrid arm uses ReportRetriever. The dense arm uses its unadjusted FAISS neighbors. Both interleave per-filing results in selection order for this diagnostic. Prose with no exact row link is **unjudged**. No narrative relevance labels exist here. These numbers cannot be substituted for financial Precision@5.

| Search | Linked targets / 70 | All inputs found / 45 | Mean target recall | Median ms | p95 ms |
|---|---:|---:|---:|---:|
| dense | 35 | 19 | 56.7% | 4.34 | 9.67 |
| hybrid | 50 | 29 | 73.3% | 5.43 | 11.66 |

One warmup and three measured passes used preloaded reports. These times cover only retrieval. No repeated normalized text occurred inside the returned lists. The complete indexes had 17 excess normalized text copies within filings across pages and zero identical text repeats on the same page. Repeated disclosures can be valid. Keep the financial path for exact figures.

## Recommendation

Retain the original retrieval and scoring baseline. In a future change, restrict the **context sent for financial verification** to validated plan keys after checking company and fiscal scope. Preserve the raw candidate list for diagnostics, require unique inputs before calculating and fail closed on ambiguity. Verify three-input ratios, aliases, mixed years, restated values and conflicting issuer names on a held-out set before enabling it. Track returned-context relevance, missing-case candidate count, complete evidence coverage and latency alongside fixed Precision@5. Evaluate semantic thresholds or a learned reranker only after independently labeling prose and notes. No production change was made.

## Reproduction

From the project root with the existing virtual environment, run the following. The live step consumes Gemini quota and resumes saved cases. All new results are confined to this audit directory.

~~~powershell
python -m scripts.retrieval_audit
python -m scripts.audit_semantic
python -m scripts.retrieval_audit --live
python -m scripts.retrieval_report
~~~
