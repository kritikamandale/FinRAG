# FinRAG comparison on Berkshire Hathaway’s 2024 annual report

## Updated pipeline regression test

The final Gemini run passed **20/20** on the same questions, compared with the original table-aware **17/20** and basic **11/20**. All 18 answerable questions matched their designated reference text and page within five retrieved records. The median successful query took 0.97 seconds. One timeout was retried. The basic and original table-aware results are from the initial comparison below.

The updated retriever blends dense similarity with row-label overlap, gives consolidated statements priority unless the user asks for parent-only data, and interleaves separate searches for multi-part questions. It can restore a missing monetary scale from a matched table caption. This is a heuristic and does not establish that every amount and date is correctly paired.

| Original missed question | Final reviewed response | PDF page |
|---|---|---|
| 4. Operating cash flow | USD 30,592 million in 2024 and USD 49,196 million in 2023 | 92 |
| 9. Total liabilities | USD 502,226 million in 2024 and USD 499,208 million in 2023 | 89 |
| 13. Premiums and GEICO headquarters | USD 88,257 million and Chevy Chase, Maryland | 90 and 25 |

The first revision passed 19/20. It substituted 2023 for 2034 in question 19. After adding the requested-year check, the final run correctly returned insufficient evidence for both future questions. The 20 questions influenced these changes. This measures regression performance on known examples. Unseen reports and new questions still need testing.

[Final answers and original table-aware answers](v2.csv) · [Reviewed results for the frontend](v2.json)

Run `.\.venv\Scripts\python.exe benchmark.py --final --live` from the project root to run or resume the final comparison. It uses the two index files specified below, but calls Gemini only for the updated variant. Completed cases are cached in data/live-final. Rename that folder to start a fresh run. The published CSV and JSON are manually reviewed snapshots. They do not update automatically. The old code path for table-aware retrieval has changed, so preserve the original caches and comparison CSV.

## Original comparison

Table-aware RAG answered **17 of 20** questions correctly. Basic RAG answered **11 of 20**. Seven answers improved, one got worse, ten passed in both versions and two failed in both. The difference was 30 percentage points on this sample.

[Side-by-side answers and scoring](comparison.csv) · [Source PDF](https://www.berkshirehathaway.com/2024ar/2024ar.pdf) · [Benchmark](../benchmark.py)

| Question group | Basic | Table-aware |
|---|---:|---:|
| Single financial lookup | 5/8 | 8/8 |
| Compare two years | 1/4 | 2/4 |
| Table and narrative | 0/3 | 2/3 |
| Prose | 3/3 | 3/3 |
| Unsupported future figures | 2/2 | 2/2 |

## What changed

Both systems used the same 150-page PDF, local quantized BGE-small-en-v1.5, normalized FAISS inner product, top five results, Gemini 3.1 Flash-Lite, prompt, JSON schema and validator. Basic used 460 plain-text chunks. Table-aware used 634 records including rows from 11 detected tables and expanded short parent tables. This measures the whole representation change, including context size. It cannot isolate the effect of any single step.

| Measurement | Basic | Table-aware |
|---|---:|---:|
| All designated reference pages retrieved | 12/18 | 16/18 |
| All designated page and text matches in top five after expansion | 11/18 | 15/18 |
| Average evidence characters per request | 11,920 | 4,691 |
| Median successful end-to-end time | 1.19 s | 1.20 s |
| Mean successful end-to-end time | 2.79 s | 3.34 s |

The evidence check requires each reference’s strings within one retrieved record from its designated page. It excludes the two unsupported questions. It is a proxy for retrieval quality. Valid alternative pages can be missed. For example, both systems correctly cited page 55 for the loss in question 18 instead of the designated page 90. The final answer review accepted that source. Character counts include whitespace and do not measure token usage or cost.

## How answers were graded

The questions and reference strings were set before generation. The final pass/fail rubric was applied manually after the run. A pass requires all requested facts, correct period, reporting scope, sign, magnitude and relevant PDF citations. An answer in millions needs the scale. A per-share amount with explicit share class and share basis was accepted without a currency symbol. Missing parts fail the entire question. A correct refusal passes on the two future questions only. Ignoring missing millions in questions 9 and 12 gives 12/20 versus 18/20.

The consolidated statement was the target for question 4, though the wording did not specify this. Basic gave consolidated operating cash flows on page 92. Table-aware gave parent-only figures from page 142 without identifying the scope. Dropping this question gives 10/19 versus 17/19. The next improvement to test is filtering by reporting entity and preserving scale in generated answers.

This is one run with a small, deliberately table-heavy sample. Questions 1, 8 and 15 appeared in earlier smoke tests. Excluding those gives 8/17 versus 14/17. The model was called once successfully per question and variant, alternating order. One timeout and one rate limit were retried. Timings exclude index construction, failed requests and retry waits. Do not extrapolate to other reports or treat this as a production reliability estimate.

## Repeat the benchmark

Run from the project root in the configured environment. Both indexes already exist locally. For a clean checkout, download the linked PDF to data/berkshire-2024.pdf and rebuild the two indexes first.

```powershell
.\.venv\Scripts\python.exe -m finrag index data/berkshire-2024.pdf --baseline --store data/basic.npz
.\.venv\Scripts\python.exe -m finrag index data/berkshire-2024.pdf --store data/berkshire.npz
.\.venv\Scripts\python.exe benchmark.py
.\.venv\Scripts\python.exe benchmark.py --live
```

The last command sends public excerpts to Gemini and consumes quota. Each completed case is cached under data/retrieval or data/live. Rename those folders before starting a fresh run or changing questions. The CSV is a reviewed snapshot. Regrade new answers before comparing them.
