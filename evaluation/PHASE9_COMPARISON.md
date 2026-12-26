# Narrative corrections and PDF ingestion · Phase 9

This is a regression test. Six previously missed questions informed the changes. They cannot serve as a new independent assessment. The comparison checks the exact Phase 8 question JSON, PDF manifest, runner, grader and review script byte for byte. The production retriever contains no lookup by test ID, report page or expected answer.

| Metric | Phase 8 Local | Current Local | Phase 8 Gemini | Current Gemini |
|---|---:|---:|---:|---:|
| Overall | 74/80 | 80/80 | 73/80 | 76/80 |
| Narrative | 19/25 | 25/25 | 19/25 | 24/25 |
| Financial | 40/40 | 40/40 | 39/40 | 37/40 |
| Safe refusals | 15/15 | 15/15 | 15/15 | 15/15 |
| Narrative Recall@5 | 96% | 100% | 96% | 100% |
| Narrative Precision@5 | 23.2% | 24% | 23.2% | 24% |
| Narrative MRR | .870 | 1 | .870 | 1 |
| Narrative context precision | 80% | 100% | 80% | 100% |
| Narrative context recall | 78% | 100% | 78% | 100% |
| Narrative citation completeness | 22/28 | 28/28 | 22/28 | 27/28 |
| Financial citation completeness | 64/64 | 64/64 | 62/64 | 59/64 |
| Provider errors | — | — | 1 | 4 |

Both routes now answer the six targeted cases correctly. Financial retrieval remained at 100% recall and 32% fixed-slot precision. Source checks passed for all 92 Local and 86 Gemini citations. Failures remain in the denominator. Gemini returned 504 on Q9, Q25 and Q39 and an unspecified provider error on Q60. Q32 recovered. Among the 75 questions without a provider failure in either run, Gemini improved from 69 to 75 correct. No retries were used to replace these observations. The live run recorded 65 provider calls, 15,251 reported tokens and provider median / P95 of 1.10 / 23.15 seconds.

## What changed

- Q46 now searches individual list items. An operating expense bullet previously competed as part of a long string containing unrelated metrics.
- Q50 benefits from normalizing common advertising and ability terms, improving the match to platform restrictions.
- Q54 carries recurring subject words into follow-up clauses and favors concise finance-related section headings. The same dependency also occurs on other pages. The original rubric requires the annotated page.
- Q55 distinguishes an explicit business objective from incidental references to pricing.
- Q59 tracks segment headings across adjacent chunks and pages and penalizes a mismatched fiscal year or opposite movement in a causal subject.
- Q62 recognizes escalation language and matches it against increases in risk exposure.

All changes use the existing BGE and lexical ranking and preserve source extracts. These heuristics do not guarantee segment or period correctness for arbitrary layouts. A separate run of the older 30-question narrative suite passed 27/30 locally. Cases 16, 19 and 20 missed its strict rubric. There is no paired Phase 8 capture for that older suite in this comparison. [Older suite output](independent/phase9/legacy.json).

## Upload performance

The same Walmart FY2024 PDF was copied to a fresh temporary directory in each profile. The serial worker took **110.20 s**. Overlapping extraction and embedding alone took 108.10 s. Adding the layout check brought the final profile to **62.76 s**, a 43.0% reduction in elapsed time. Stage timings overlap and should not be summed. This is one measurement per configuration on a shared workstation, with variable load.

A single background thread embeds consecutive groups of 64 texts while the next pages are extracted. The PDF stays on the parser thread. At most two batches wait for collection and results are consumed in original order. Only uploads use the new layout check. For pages with no drawing band tall enough for a default pdfplumber vertical edge, the worker skips the expensive grid search. Borderless extraction and text chunking still run. Uncertain drawing data falls back to the full grid finder. Unusual vector graphics and scanned reports need broader testing.

The complete metadata digest matched across all profiles with 180 pages, 693 chunks, 14 tables and 168 table rows. Every vector was compared at the same record position. Minimum cosine similarity was 0.99999976. These are content and alignment checks on this filing. The original public snapshots were preserved.

The fresh authenticated upload took 121.97 seconds compared with 200.10 seconds in the archived Phase 8 API workload, a 39.0% reduction. Worker tree RSS peaked at 797.4 MiB. Two concurrent repeats reused the one build. The new API probe only exercises uploads, while the earlier run followed query workloads. Machine load varied. The isolated profile and the API measurement are separate experiments.

## Evidence

[Question review](independent/phase9/REVIEW.md) · [Paired CSV](independent/phase9/comparison.csv) · [Local grades](independent/phase9/local-grades.json) · [Gemini grades](independent/phase9/gemini-grades.json) · [Serial profile](independent/phase9/before.json) · [Overlap only](independent/phase9/after.json) · [Final worker](independent/phase9/screened.json) · [API timings](independent/phase9/operations-final.json)

Run from the repository root with the project virtual environment. Offline scoring reads existing responses. For a fresh experiment use a separate working copy without the Phase 9 capture files, run the module ending in .run once locally and optionally with --live for Gemini. Live runs send public evidence and consume provider quota. Run profiling in a copy to preserve recorded measurements.

~~~powershell
python -B -m evaluation.independent.phase9.score
python -B -m evaluation.independent.phase9.review
python -B -m evaluation.independent.phase9.compare
python -B -m evaluation.independent.phase9.profile before
python -B -m evaluation.independent.phase9.profile screened
python -B -m evaluation.independent.phase9.upload
~~~

The [Phase 8 release restrictions](PHASE8_COMPARISON.md) still apply. No deployment or server restart was performed.