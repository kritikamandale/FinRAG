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
| Commentary questions, local | 119 of 130 |
| Commentary questions, live Gemini | 118 of 130 |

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

A case passes only if the answer quotes the labelled details from the labelled page. Questions about things that did not happen must be refused.

| Set | Questions | Previous version | Now | Live Gemini, before | Live Gemini, now |
|---|---:|---:|---:|---:|---:|
| Older questions | 28 | 27 | 27 | 27 | 27 |
| New set 1 | 20 | 16 | 19 | 16 | 19 |
| New set 2 | 20 | 19 | 20 | 16 | 18 |
| New set 3 | 38 | 23 | 31 | | 31 |
| New set 4 | 24 | 16 | 22 | | 23 |
| **All** | **130** | **101** | **119** | | **118** |

Sets 1 to 3 showed where the engine failed and were used to improve it. **Set 4 is the fairest number.** It was scored once at 21 of 24 when the work seemed finished. A later fix for company names raised it to 22.

Of 32 questions with a false premise, 31 are refused. The previous version refused 25 of them.

### Why the earlier cases failed

There were 6 local and 9 live failures. All six local failures also failed with Gemini, so there were nine different questions.

| Question | Failed in | Cause | Now |
|---|---|---|---|
| Indigo FY2025, outlook for margins | Both | Label. Page 54 gives the reasons, the label accepts page 7 only | Still fails the label, answer is valid |
| Indigo FY2026, paint demand | Both | Label. Pages 9 and 33 give the demand drivers | Still fails the label, answer is valid |
| Asian Paints FY2023, emulsion manufacturing | Both | Ranking. The right passage was fourth, three are shown | Fixed |
| Akzo FY2024, industries that drove demand | Both | Ranking. The right passage was fourth | Fixed |
| Berger FY2025, cement plant | Both | False premise. The words occur, the event does not | Refused |
| Sirca FY2023, top line growth | Both | A filter dropped passages that say "top line" instead of revenue | Fixed |
| Berger FY2022, hydrofoil agitators | Gemini | Gemini quoted correctly. FinRAG rejected the quotation because the PDF breaks the line elsewhere | Fixed. It may cite page 127, which prints the same sentence |
| Nerolac FY2026, sector outlook | Gemini | Gemini gave no quotation, although the passage was first | Passes |
| Shalimar FY2024, profitability | Gemini | Valid quotation from page 34 | Passes |

### What was changed

1. **Concentration.** Passages rank higher when two neighbouring sentences hold most of the question's words. The result was the same for every tested weight from 0.3 to 5.
2. **Answer check.** The small ONNX model now judges whether the best sentences answer the question. If none does, the question is refused. It does not change the order of passages.
3. **Open routing.** Any question that asks for no figure is searched. Before, it needed a word from a fixed list.
4. **Quotations.** Line breaks and spaces may differ from the PDF. Every word must still match, and the text shown is the one in the PDF.
5. **Gemini** sees six passages instead of three, and is told to return nothing if the question assumes something the passages do not state.
6. **Names and years.** The answer check ignores them. The first test of the finished Space showed that adding "in FY2023" to a question caused a refusal.
7. **Apple Chemie**, a subsidiary of Indigo Paints, is no longer mistaken for Apple.

No label was changed. All 130 questions were also asked in three other phrasings that name the company and the year. The scores were 120, 118 and 120.

### Remaining local misses

| Question | What happens | Assessment |
|---|---|---|
| Two Indigo questions above | Other pages | Valid evidence |
| Asian Paints FY2026: What does backward integration strengthen? | Pages 18 and 55 | Valid evidence |
| Nerolac FY2023: How did Kaizen improve productivity? | Page 94 | Valid evidence |
| Nerolac FY2023: How does Nerolac promote a safety culture? | Pages 88, 44 and 166 | Partly answered |
| Akzo FY2022, margins. Sirca FY2023, net margin. Asian Paints FY2022, production | Refused | **Too cautious.** The report has the answer |
| Berger FY2025: Why did global inflation ease in 2024? | Pages 92 and 95 | **Weak evidence** |
| Berger FY2026: What does the app do? | Pages 33, 72 and 30 | **Weak evidence** |
| Nerolac FY2025: Why did the company stop its safety training? | Quotes safety training | **Should be refused.** It never stopped |

### Live Gemini

130 questions were sent to `gemini-3.1-flash-lite` on 31 December 2026 with the final code. There were no API errors. All 103 quotations stand on the cited page, which was checked with a second PDF reader. Every false premise was refused. Of the 12 misses, eight are valid quotations from another page or sentence, and four are refusals that were too cautious.

The same question can get another quotation on a repeat, so the score can move by two or three. Gemini never supplies figures. The API tests use simulated Gemini failures for timeouts, limits and rejected keys.

## Ranking

The ONNX model does not rank passages by default. Letting it choose the order gave no gain, neither on whole passages nor on sentences.

| Mode | nDCG | MRR | p95 |
|---|---:|---:|---:|
| Baseline, the default | .938 | .929 | 526 ms |
| BM25 fusion | .925 | .911 | 586 ms |
| Neural order | .915 | .899 | 1,008 ms |

Measured on the 28 older questions while other tests were running, so compare the times with each other only.

## What this does not show

- Whether the measure suits your purpose. EBITDA here includes other income and exceptional items, and the answer says so.
- Notes, segments and other lines outside the 14 statement lines were not all checked.
- Commentary quotations are real, but they can miss part of the explanation or come from a less relevant page.
- Unusual wording can still be refused.

## Repeat the audit

It needs the original PDFs in `data/paints/source`.

```powershell
python evaluation/accuracy.py
python evaluation/verify_operations.py
python evaluation/operations.py
python -m evaluation.run
python -m evaluation.audit_rows
python -m evaluation.narrative --set fresh4
python -m evaluation.phrasing
python -m evaluation.replay
```

`--gemini` on the narrative script calls Gemini and uses your quota.
