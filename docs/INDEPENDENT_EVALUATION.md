# Local evaluation

The two JSON sets contain 80 development and 20 held-out questions. The 100 cases comprise 25 direct facts, 20 ratios, 15 multi-year comparisons, 15 cross-company comparisons, 15 topic searches and 10 unsupported or ambiguous questions. Every fifth case was reserved before scoring. Both sets share issuers, source pages and templates. No training took place. This is a regression check with independent PDF reads, not an external analyst study.

## Labels and procedure

The reference script uses PDFium separately from the PyMuPDF ingestion code. It checks manually transcribed P&L amounts on designated PDF pages and computes expected values independently. Numeric coverage concentrates on operating revenue, after-tax results, material costs, growth and net margin. Narrative relevance means the PDFium page contains a target phrase. Negative cases use the supported annual scope and available bases. They do not measure all out-of-domain behavior.

Run `python evaluation/reference.py` to recreate the frozen labels from staged PDFs. Existing PDFium text is cached under data/ir. Run `python -m evaluation.run` to test the authenticated FastAPI SSE endpoint with an isolated test account. Inspect [checks per case](../evaluation/results.json) and [aggregate results](../evaluation/summary.json). The API suite uses local mode. The separate dense baseline is `python -m evaluation.dense`.

The wider narrative router admitted one unrelated query in the [prior run](../evaluation/pre_scope_summary.json), yielding 19/20 on the reserved split. A domain check restored abstention. The table shows regression results after this change. The reserved split has now been inspected.

| Check | Development | Reserved rerun |
|---|---:|---:|
| Answers meeting the case rule | 80/80 | 20/20 |
| Numeric case matches | 60/60 | 15/15 |
| Intended abstentions | 8/8 | 2/2 |
| Precision at 3 | 0.5741 | 0.5741 |
| Recall at 3 | 0.9258 | 0.9198 |
| Mean reciprocal rank | 1.0000 | 1.0000 |
| Context precision | 0.9630 | 1.0000 |
| Context recall | 0.9258 | 0.9198 |
| Citation correctness proxy | 0.9630 | 1.0000 |
| Citation completeness check | 1.0000 | 1.0000 |
| Unsupported evidence proxy | 0.0370 | 0.0000 |
| Mean local API latency | 83.05 ms | 27.17 ms |
| p95 API latency | 249.49 ms | 38.45 ms |
| nDCG at 3 | 1.0000 | 0.9705 |
| API failures | 0/80 | 0/20 |

Precision counts relevant distinct returned pages divided by three, including unused slots. Recall divides by all labelled pages. MRR uses the first relevant returned page. Numeric answers require every expected report, measure, unit and value within 0.0001. Context and citation precision use the same page support check, with a phrase check for excerpts. Completeness requires all returned page markers and all expected numeric pages or at least one qualifying narrative passage. The unsupported evidence proxy is one minus the fraction of supported citations per answer. A true unsupported-claim rate would require independent claim-level review and remains unmeasured.

## Narrative limitations

On the 12 development and three held-out topic questions, BGE alone retrieved 5.90% and 12.04% of matching pages at three. The hybrid route retrieved 55.47% and 51.85%. The dense diagnostic takes three distinct pages while the production route takes up to three passages, which can share a page. The small sample and literal phrase labels favour lexical search. A passing narrative case requires a single relevant excerpt. These scores do not verify completeness of management explanations, causation, all ratios or previously unseen reports.

## Narrative answers against original PDFs

The separate test uses manually selected page references and required details. The evaluator reopens each original PDF with PDFium and checks that all reference details appear on the designated physical page. The answer must cite that report and page and include every required detail there after normalising punctuation, case and spacing. Local mode returns excerpts. Live Gemini selects shorter quotations. This test can reject useful answers based on a different page and can accept a long excerpt containing the right words without explaining their relationship.

| Set | Local | Gemini 3.1 Flash Lite |
|---|---:|---:|
| FY2026 development | [14/14](../evaluation/narrative_local.json) | [14/14](../evaluation/narrative_gemini.json) |
| FY2025 regression | [5/7](../evaluation/blind_local.json) | [4/7](../evaluation/blind_gemini.json) |
| FY2024 fresh questions | [7/7](../evaluation/final_local.json) | [7/7](../evaluation/final_gemini.json) |
| Combined | 26/28 | 25/28 |

Initial FY2025 results were [3/7 local](../evaluation/baseline_blind_local.json) and [2/7 cloud](../evaluation/baseline_blind_gemini.json). The routing changes followed those results. Only the seven FY2024 questions were fresh at the final comparison. They cover the same issuers. The combined scores include development examples and cannot estimate general accuracy.

For FY2025, Indigo returned related discussion on page 54 instead of page 7. Nerolac returned no passage for the crude oil and currency question, so no model request was made. Sirca cited page 28 but the model omitted the residential and commercial detail. The [offline replay](../evaluation/replay.json) matched all 27 accepted live quotations to the current retrieval candidates and cited pages. PDFium independently located all 27 normalised quotations. This confirms text provenance only. A fresh live call may select different text.

Run `python -m evaluation.narrative` for FY2026, then repeat with `--blind` and `--final` separately for FY2025 and FY2024. Adding `--gemini` uses configured Google credentials and can consume quota and replace saved results. Archive existing runs first. Run `python -m evaluation.replay` to verify recorded quotations offline.

See the [paired retrieval and RAGAS measurements](RAG_ENGINEERING.md). The live Gemini results above are historical. These changes were tested with local retrieval and simulated provider responses.
