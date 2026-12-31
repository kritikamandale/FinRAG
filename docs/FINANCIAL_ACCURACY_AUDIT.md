# Financial accuracy audit

31 December 2026. **No qualified financial analyst has reviewed these answers.** This is a technical check against the published reports.

## Result

| Check | Result |
|---|---:|
| Figures equal to an independent reading of the PDF | 2,778 of 2,778 |
| Citations with the amount printed on the cited page | 2,778 of 2,778 |
| Questions correctly refused | 93 of 93 |
| Growth and change figures found side by side on the page and recomputed | 1,952 of 1,952 |
| Reviewed question set | 1,518 of 1,518 |
| API regression questions | 100 of 100 |
| Ledger rows found on their page | 3,478 of 3,478 |
| Commentary questions, local | 62 of 68 |
| Commentary questions, live Gemini | 59 of 68 |

These are the results after the fixes below. The first run of this audit found wrong answers.

## Method

`evaluation/statements.py` reads the 35 PDFs with PDFium. FinRAG reads them with another library. The script has its own label patterns and does not use FinRAG's ledger. Ratios, changes and unit conversions are recomputed with exact fractions.

- The question always sets the company, basis and year itself, while a different report is selected.
- 16 rows with an unusual layout were read by eye. They are listed in `evaluation/accuracy.py`.
- When the two readings differed, the printed page decided. Every difference that remained at the end came from the checking script: ratio tables, joint venture summaries, or a heading read as a total. The script was corrected with general rules, so it was developed with sight of these differences.

[accuracy.json](../evaluation/accuracy.json) holds one record for each check: question, company, metric, year, expected and actual value, PDF, page, evidence, citation, calculation and verdict.

| Kind | Checks |
|---|---:|
| Amounts, 14 statement lines | 980 |
| Ratios and derived measures | 669 |
| Absolute changes | 408 |
| Percentage changes | 408 |
| Crore, lakh, million, billion and thousand | 175 |
| Five-year trends | 105 |
| Comparisons of all companies | 66 |
| Follow-ups | 28 |
| Questions that must be refused | 32 |

The amounts cover standalone and consolidated statements, several names for each company and measure, and eight ways to write a year.

## Wrong answers found and fixed

| Question | Wrong answer | Now |
|---|---|---|
| Kansai Nerolac PAT FY'25 | 575.84, the FY2026 figure | 1,109.33 |
| Kansai Nerolac PAT fiscal 25, FY-25, '25 | 575.84 | 1,109.33 |
| Kansai Nerolac PAT FY 205 | 575.84 | Refused, the number is named |
| Kansai Nerolac PAT last year | 575.84 | Asks for the year |
| Berger revenue FY2025. Then: And its percentage growth? | 11,544.71 crore | 3.0877 % |
| Sirca standalone current assets FY2024 | Refused | 282.8252 crore |

The first three are the most serious kind of error, because nothing showed that the year was wrong. Earlier tests always wrote years as FY2025 or FY25.

## Earlier findings on changes and growth

The Phase 5 defects stay fixed. The percentage movement in EBITDA for Asian Paints FY2025 is −24.3817 %, and the change is −2,049.51 crore, both from page 223.

78 of 789 comparative amounts differ from the figure in the previous year's report, because companies restate or regroup. FinRAG uses the newer report and says so.

## Commentary questions

The older set of 28 questions had been used during development. Two new sets of 20 were written from randomly chosen report sentences. The first was scored before the code was changed.

| Set | Before | After | Live Gemini |
|---|---:|---:|---:|
| Older questions, FY2024 to FY2026 | 27 of 28 | 27 of 28 | 27 of 28 |
| New set 1 | 14 of 20 | 16 of 20 | 16 of 20 |
| New set 2 | not measured | 19 of 20 | 16 of 20 |

Set 2 scored 16 before the refusal rule was tightened, so its final score is not a blind result. A case passes only if the answer quotes the labelled details from the labelled page.

### Misses of the local mode

| Question | What happened | Assessment |
|---|---|---|
| Indigo FY2025: What factors supported the outlook for improving margins? | Quotes page 54, not page 7 | Correct evidence from another page. It names lower material costs and premium products |
| Indigo FY2026: What is supporting paint demand in India? | Pages 9, 33 and 31, not 32 | Correct evidence from another page |
| Akzo FY2024: Which industries drove demand in the coatings business? | Pages 23, 6 and 25, not 18 | Partly answered |
| Sirca FY2023: What drove top line growth despite challenges? | Page 15, another paragraph | Partly answered |
| Asian Paints FY2023: How did emulsion manufacturing improve margins? | Pages 69, 137 and 43 | **Wrong evidence** |
| Berger FY2025: Why did the company acquire a cement plant? | Quotes text about plants | **Should have been refused.** It never did |

The Indigo case is the known failure. Page 7 says "improvement in our margins" while the question says "improving", so the passage was dropped. Word forms now match, but page 54 still ranks first and gives the reasons more fully. The strict label was left unchanged.

### Live Gemini

68 questions were sent to `gemini-3.1-flash-lite` on 31 December 2026, without any API error. This was a live test, not a replay. All 56 quotations it chose stand on the cited page. Of the nine misses, four are correct quotations from another page, three are refusals, one is partial, and one is the cement plant question. Gemini never supplies figures.

The API tests use simulated Gemini failures for timeouts, limits and rejected keys.

## Ranking

The ONNX reranker stays off. It finds no more evidence and takes longer.

| Mode | 68 questions | nDCG | p95 |
|---|---:|---:|---:|
| Baseline, the default | 62 | .912 | 232 ms |
| BM25 fusion | 64 | .898 | 373 ms |
| Neural reranker | 63 | .902 | 794 ms |

nDCG and p95 are from the 28 older questions. Fusion gains two answers on one set and none on the other, which is too little to change the default.

## What this does not show

- Whether the measure suits your purpose. EBITDA here includes other income and exceptional items, and the answer says so.
- Notes, segments and other lines outside the 14 statement lines were not all checked.
- Commentary quotations are real, but they can miss part of the explanation.
- Unusual wording can still be refused.

## Repeat the audit

It needs the original PDFs in `data/paints/source`.

```powershell
python evaluation/accuracy.py
python evaluation/verify_operations.py
python evaluation/operations.py
python -m evaluation.run
python -m evaluation.audit_rows
python -m evaluation.narrative --set fresh
python -m evaluation.replay
```

`--gemini` on the narrative script calls Gemini and uses your quota.
