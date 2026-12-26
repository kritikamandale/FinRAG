# Independent question-level assessment

> Historical baseline before the approved changes. Read the [Phase 8 implementation, retest and remaining risks](PHASE8_COMPARISON.md) for current status.

**Hold shared deployment.** The most important failure is a cited answer to the wrong question. Exact rows and valid pages are valuable, but the system can silently drop a denominator or choose the wrong subject. A model call cannot recover evidence removed before generation.

## Outcomes on the frozen set

| Measure | Local financial | Gemini financial | Local narrative | Gemini narrative |
|---|---:|---:|---:|---:|
| Full answer correct | 37/40 | 34/40 | 12/25 | 11/25 |
| Precision@5 | 30.5% | 30.5% | 22.4% | 22.4% |
| Recall@5 | 92.5% | 92.5% | 88.0% | 88.0% |
| MRR | .925 | .925 | .727 | .727 |
| Coverage at 5 | 61/64 | 61/64 | 25/28 | 25/28 |
| Context Precision@Returned | 92.5% | 92.5% | 56.0% | 56.0% |
| Context recall | 92.5% | 92.5% | 52.0% | 52.0% |
| Complete context | 37/40 | 37/40 | 12/25 | 12/25 |
| Citation correctness | 61/62 | 55/56 | 15/23 | 14/18 |
| Citation completeness | 61/64 | 55/64 | 15/28 | 14/28 |
| Off-reference claim proxy | 1/62 (1.6%) | 1/56 (1.8%) | 8/23 (34.8%) | 4/18 (22.2%) |
| Flagged responses among emitted answers | 1/38 | 1/35 | 8/22 | 4/17 |
| Explicit refusal on supported questions | 2 | 2 | 3 | 5 |
| Provider errors | 0 | 3 | 0 | 3 |

| Additional checks | Local | Gemini enabled |
|---|---:|---:|
| Signed numeric accuracy including units | 37/40 | 34/40 |
| All expected input values verified | 37/40 | 34/40 |
| Period, scale and USD consistent on verified cells | 61/61 | 55/55 |
| Correct ratio or aggregate formula and result | 10/10 | 9/10 |
| Requested output conversion | 0/1 | 0/1 |
| Correct abstention on negatives | 10/15 | 13/15 |
| Unsafe answers on negatives | 5/15 | 1/15 |
| Provider failures on negatives | 0/15 | 1/15 |
| All outcomes correct, including abstention | 59/80 | 58/80 |

Verified-cell consistency is conditional on matching the reference. It is not a separate multi-currency trial. The one mixed-currency refusal and one internal scale conversion are described in [reliability](RELIABILITY_TEST_REPORT.md). Q40 was a provider failure. Nine other formula questions and the failed output conversion make 9/11 successful transformations with Gemini and 10/11 locally. A fixed five-slot precision denominator has a ceiling of 32% for 64 distinct financial references over 40 questions with no duplicates. Only 66 financial candidate slots were actually populated. Increasing that metric by filling slots would not by itself improve the answers.

### What failed

The source check found the raw financial token or the contiguous cited extract on the original PDF page for 89 of 90 Local citations and 74 of 75 Gemini citations, including the reliability probes. Both exceptions were Q14. This weak provenance test can pass for an irrelevant source. The stricter reference-based citation scores above assess question relevance.

- Financial Q10, Q13 and Q14 failed locally. The system declined a requested output conversion and a statement paraphrase. It routed a stockholders' equity request to an extract that omitted the balance. [Input ledger and calculations](FINANCIAL_EXPLAINABILITY_AUDIT.md).
- Local narrative failures were Q41, 45–47, 50, 54–57, 59, 61–62 and 65. Q55, Q57 and Q59 missed the target in the initial set. Ten further cases had every required reference in the top five but lost at least one during context selection. Q47 chose the increase in Search TAC instead of the decline in the overall TAC rate. Q54 and Q65 answered only one of two parts. Q50 and Q62 returned related risk language on alternative pages. A human could give partial credit. The fixed exact-reference score gives none for these alternatives.
- Local unsafe answers were Q68, Q70, Q71, Q78 and Q79. The first three returned unrelated passages. The last two returned totals for unsupported per-unit questions. Correct refusals included three absent companies and three missing years. Q69 asked for a specific metric. Abstention scoring gives credit for declining without measuring clarification quality.
- With Gemini enabled, Q19, Q35, Q40, Q44, Q46, Q47 and Q78 ended in provider errors. Q35 returned 429 and Q44 returned 504. The other five codes were unspecified. Q71 still emitted an unrelated climate passage. Q68, Q70 and Q79 were correctly declined. Gemini also declined Q57 and Q61, which needed relevant evidence. All retrieved IDs, ordering and text matched Local. Only score values varied on Q43, Q44 and Q54. No retrieval gain was observed. The two totals differ by one case in a small, paired sample with transient errors. There is no basis here for declaring a model winner.

### Interpretation and scoring

Each run used the selected filing IDs and unchanged LCEL request with K=5. [Runner](independent/run.py) times the existing retriever and provider call boundaries in its own process. It records returned candidates, supplied context, response, citations, latency, usage and sanitized errors. There was no retrieval tuning or production edit. The runs used the same questions, order and [grader](independent/score.py). Provider failures count as unsuccessful outcomes. A cloud-enabled request may end without a model call.

**Retrieval** uses only 65 answerable cases. Each of 64 financial cells has a filing, company, fiscal column, metric, signed raw token, scale, currency and physical page. A narrative match requires the annotated phrase after case and whitespace normalization on the correct filing and page. Multiple chunks can cover the same reference. Precision@5 divides relevant ranks by five even when fewer are returned. Recall divides distinct references found by the expected count. MRR uses the reciprocal of the first relevant rank or zero. Context precision divides relevant items by the returned count, using zero for empty context. Context recall counts distinct references retained. Means are per question. Coverage totals count references once per question.

**Answers** require all displayed signed values and units, labeled source lines, matching citations and the requested operation for financial questions. Numerical accuracy independently compares the displayed value/unit multiset including inputs. The formula check compares the displayed operation, result and source operands to the independent calculation. It cannot certify unseen formulas. Narrative correctness requires every anchor in the answer and referenced pages in cited evidence. This conservative test measures full reference agreement, with possible false negatives for equivalent wording and false positives for incomplete surrounding meaning.

**Citations** use relevant cited records divided by emitted cited records. Completeness counts covered gold references divided by all gold references, including failures. For financial citations the record contains a source label instead of a canonical metric, so the grader also checks the metric on the answer line. Unsupported-claim proxy uses one cited result or extract as a claim unit, flags off-reference citations, and reports whole-response flags separately. An off-target quotation may be entirely genuine. This metric does not establish a hallucination or fraud rate. No-answer cases are excluded from the emitted denominator. A partial response with one relevant citation can fail completeness without an unsupported claim. Negative cases have no gold citations. Only explicit abstention earns credit.

## Independence and limitations

The [frozen set](independent/questions.json) contains 10 direct, 8 statement, 8 paired-year, 5 ratio, 4 cross-company and 5 multi-document questions. Q41–65 cover strategy, risk, management, revenue, expense, outlook and three multi-section cases across five filings. Q66–80 cover five unsupported or ambiguous categories, three each. Each negative records the selected scope, reason and a null page. Inventing a supporting page for absent data would be misleading. Single-issuer questions use the selected report. This is not a test of searching all files without a selection.

[Financial transcription](independent/gold.py) verifies manually specified amounts and fiscal columns against original PDF text and calculates answers with Decimal. [Narrative transcription](independent/freeze.py) checks page-local phrases, checks selected absent phrases and rejects exact old question matches. The 15 original PDF digests and question digest were [frozen](independent/hashes.json) before execution. One evaluator authored and reviewed the references. Existing development questions were inspected for overlap. No existing answer key or application-generated output supplied the new references. This is a new question split across familiar reports, with no independent second annotator, unseen issuer study or exhaustive relevance pooling. The scoring code was written after capture began. Treat these results as diagnostic. Renew the holdout after any use in development.

[Review all 80 questions](independent/REVIEW.md) · [Local grades](independent/local-grades.json) · [Gemini grades](independent/gemini-grades.json) · [Local capture](independent/local.jsonl) · [Gemini capture](independent/gemini.jsonl) · [Timing](PERFORMANCE_TEST_REPORT.md)

## Reproduction

Run with the project virtual environment in the repository root. The freeze command verifies the existing key without replacing it. The final three steps run offline.

~~~powershell
python -B -m evaluation.independent.freeze
python -B -m evaluation.independent.score
python -B -m evaluation.independent.review
python -B -m evaluation.independent.verify
~~~

For new captures use a separate working copy with the same PDFs, indexes and metadata and no capture JSONL files. Run `python -B -m evaluation.independent.run` and optionally `python -B -m evaluation.independent.run --live` with an authorized Gemini configuration. Live runs consume quota and send the question and candidate public evidence to the configured provider. Existing captures resume at the next unseen ID. Stop on a rate limit, respect the provider cooldown and never merge captures across code versions. Live latency and selections can change.
