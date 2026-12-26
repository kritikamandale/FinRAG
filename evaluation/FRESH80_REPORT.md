# FinRAG · fresh 80-question generalization test

**Decision — retain human review for financial answers and restrict use to a controlled pilot.** A valid filing citation can still identify the wrong company, subject or scale. The new set exposed failures that the previous test, now used for regression, did not capture.

## Outcomes

| Measure | Phase 9 Local | Fresh Local | Phase 9 Gemini | Fresh Gemini |
|---|---:|---:|---:|---:|
| Overall | 80/80 | 54/80 (67.5%) | 76/80 | 48/69 resolved* |
| Financial | 40/40 | 31/40 | 37/40 | 31/40 |
| Narrative | 25/25 | 15/25 | 24/25 | 9/21 resolved* |
| Correct abstention | 15/15 | 8/15 | 15/15 | 8/8 resolved* |
| Provider errors | — | — | 4 | 3 rate limits |

These columns compare **different questions** on the same application. They are not a before-and-after intervention. The old set informed development and is a poor predictor of performance on unfamiliar questions. Different filing formats and task difficulty also contribute. There was no retrieval tuning, relabeling, production edit or exclusion of unsuccessful calls.

*Gemini is incomplete.* The configured gemini-3.1-flash-lite integration reached its daily quota. Q1–59 ran through the normal cloud-enabled path. Of 54 calls, 51 completed with usage metadata and three returned 429 (Q57–59). There were two cooldowns. The final request confirmed a daily restriction. Ten additional cases finished without needing Gemini when the remaining 21 requests ran up to the provider boundary. No model response was simulated. The 11 pending cases are Q60, Q62, Q63, Q65, Q67, Q69, Q70, Q75, Q76, Q79 and Q80.

The 69 outcomes include the three provider errors as failures. There is no final Gemini accuracy for all 80. On the **66 questions with pipeline outcomes in both modes and no provider error**, both got the same 48 right (72.7%). That comparison is biased toward easier refusal cases. All seven reliability prompts that Local answered unsafely are pending in Gemini. No conclusion about safer abstention is supported. Gemini declined Q17, Q29, Q41, Q42, Q44, Q52 and Q55 where Local gave a partial or irrelevant answer. The grader scores both as misses.

The [live capture](independent/fresh80/gemini.jsonl) contains only real attempts. The [partial capture](independent/fresh80/partial.jsonl) additionally records the pre-provider decisions. PendingQuota indicates work blocked before dispatch. Use the CSV status column to distinguish pending records from failed attempts. The raw grade files encode all pending rows as non-passes. The aggregates above exclude them.

### Retrieval and evidence

| Metric | Financial | Narrative |
|---|---:|---:|
| Precision@5 | 27.0% | 17.6% |
| Recall@5 | 86.25% | 80.0% |
| Reciprocal rank, mean | .875 | .740 |
| Complete evidence at 5 | 34/40 | 20/25 |
| Context precision, per question | 85% | 60% |
| Context recall, per question | 86.25% | 60% |
| References retained | 54/64 | 16/28 |
| Complete final context | 34/40 | 15/25 |

The original scorer divides precision by five even when fewer items are returned. Recall and context precision are averaged per question, with zero when none of the required evidence is returned. Retrieval excludes all 15 negatives. An earned citation must match the filing, physical page and reference cell or normalized anchor. The answer must include every requested input and output, correct scale and period. Narrative matching is deliberately strict. Alternative wording or valid evidence elsewhere may lose credit. Missing one part of a multi-part question fails the whole answer. A negative earns credit only for explicit refusal. This does not evaluate the helpfulness of clarification.

| Citation checks | Local | Gemini |
|---|---:|---:|
| Financial relevant / cited | 54/57 | 51/51 |
| Financial completeness | 54/64 | 51/64 |
| Narrative relevant / cited | 16/25 | 10/12 |
| Narrative completeness | 16/28 | 10/28 |

Local numerical agreement was 31/40. Local emitted 35 financial answers and declined five. On the 25 narrative questions it emitted 23 and declined two. Off-reference citations are a relevance warning, not proof that a quotation or amount was invented. The independent source check located the raw token or contiguous passage for 88 of 89 Local citations. Q58 included a stitched cash-flow heading that did not appear as a single contiguous span. Gemini citation completeness uses the full fixed reference denominator, including unanswered and pending questions. These counts are provisional. Both routes had identical pre-generation evidence matches for all questions.

## What failed

1. **Wrong issuer or unsupported scope.** Local Q75 returned Walmart capital expenditures for Home Depot. Q76 gave Apple current liabilities for Sony. Q79 and Q80 returned company totals for hot dog combos and Instagram dark mode. These are unsafe answers even though the reported totals exist. Local correctly declined all three unavailable years but only one of three unsupported issuers, one of three missing measures and one of three ambiguous requests.
2. **Incomplete or extra figures.** Local Q2 returned 43,889 million USD instead of the requested 43.889 billion. Q17 displayed Apple's 180,683 million USD gross margin as an input but led with an unrequested margin percentage. Q21 omitted the comparative year. Q29 calculated the requested 2020 ratio and also treated the filing year as another target. The score intentionally gives no credit for these partial responses. The four misses have different consequences from inventing a number.
3. **Routing and unsupported wording.** Q15 asked about purchases of property and equipment. Q23 asked for two figures in millions. Q27 described liquidity coverage. Q34 and Q40 used plural cash-flow terms. Local declined all five. Several explanations (Q41, Q42, Q44 and Q55) became total revenue queries. Q61, on extinguishment of debt, was declined.
4. **Relevant evidence lost after retrieval.** Q43, Q48, Q52, Q58 and Q64 had all required references within five ranks, but the responses missed the answer. In Q48 the passage explains why the loss grew, while the question asked why costs grew. Q64's comparative-year check rejected the passage. Correct page numbers alone do not establish the requested causal relationship.

**Priorities for a later iteration** — reject unresolved issuers and unsupported product scopes before sending data to the model. Distinguish the source filing year from the requested accounting period. Check the expected type of answer and the subject of a causal clause before selecting a single sentence. Keep this set for regression after using the findings, then repeat with new independently reviewed reports.

## Independence and reproducibility

- 80 original questions on 11 already indexed reports from 8 companies. None of those 11 reports was selected in the previous 80-question benchmark. This is a new question and filing split relative to that benchmark. The model and application have seen these companies and the repository contains other development suites. This does not establish generalization to unseen issuers.
- The original PDFs supplied the source text, year columns and signed monetary values. Calculations use Decimal independently of FinRAG. The key has 10 direct figures, 8 statement questions, 8 paired-year questions, 5 ratios, 4 cross-company questions and 5 multi-document calculations. The 25 narrative prompts include three multi-section questions. There are three probes in each of five reliability categories.
- [Financial transcription](independent/fresh80/gold.py) and [freeze script](independent/fresh80/freeze.py) use original documents without application imports. The freeze rejects normalized verbatim overlap against 180 historical entries. That check cannot rule out conceptual similarity. Q8 happens to share a numerical value with an older question about a different issuer, metric and year. Its own cell was independently verified. Missing information and ambiguous questions have no invented page references. Answers were prepared by one evaluator without a second human adjudicator.
- The [manifest](independent/fresh80/hashes.json) froze the question set and source digests before capture. Question SHA-256 is `fea65f96843908342f0e81134a6b7c51a3ec63f31a80a1dd039045d246358b53`. The Phase 9 runner and grader are unchanged. This tests the selected-report LCEL pipeline, excluding UI and network ingress. Report selection was provided, not inferred across the whole corpus.
- [Questions](independent/fresh80/questions.json) · [Full review](independent/fresh80/REVIEW.md) · [Paired results](independent/fresh80/results.csv) · [Digest manifest](independent/fresh80/hashes.json) · [Local ledger](independent/fresh80/local-ledger.json) · [Gemini ledger](independent/fresh80/partial-ledger.json) · [Local grades](independent/fresh80/local-grades.json) · [Gemini grades](independent/fresh80/partial-grades.json)

Reproduce the scoring from the project root with the existing virtual environment. The commands below use captured outputs and require no provider calls.

~~~powershell
python -B -m evaluation.independent.fresh80.freeze
python -B -m evaluation.independent.fresh80.score local
python -B -m evaluation.independent.fresh80.partial
python -B -m evaluation.independent.fresh80.partial_review
~~~

After a quota reset, resume with `python -B -m evaluation.independent.fresh80.run --live`. The runner starts at Q60, preserving the three recorded errors. When the live file reaches 80 rows, run the modules ending in .score, .review and .audit without arguments to create the full comparison. Preserve a separate copy of the current partial results before resuming.

For new captures use a separate copy without the two JSONL outputs. Run `python -B -m evaluation.independent.fresh80.run` and then the same command with `--live` for Gemini. Live requests send public evidence to the configured model and consume quota. The runner resumes at unseen IDs only. Preserve the first pass for fair comparisons.