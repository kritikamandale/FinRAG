# Expanded financial RAG evaluation

Gemini completed 50/50 questions using gemini-3.1-flash-lite. Local completed 50/50. Only completed rows enter each column.

## Scope

The [questions](questions.json) cover 30 annual reports from 10 issuers across FY2021–25. The distribution is 10 direct lookups, 10 statement questions, 10 paired years, 5 ratios, 5 cross-company lookups, 5 multi-document calculations and 5 unavailable requests. References were transcribed from this library and checked against physical PDF pages for signed tokens and years. The reference script uses separate arithmetic. Source selection and extraction informed case design. This is an in-library regression suite with known document selections, not a blind or independently annotated test.

The API and runner share the structured route. The runner reads the same statement metadata directly. Only the question and scoped candidate cells go to Gemini. The model returns IDs and signed values. Python checks all required inputs, calculates and renders citations. An invalid selection yields an abstention. The model column measures exact cell selection before that guard. This does not evaluate free-form Gemini prose, global document discovery, FAISS recall or questions about notes and management discussions.

## Overall

Metric | Local | N | Gemini pipeline | N
---|---:|---:|---:|---:
Recall@5 | 100.0% | 45 | 100.0% | 45
Precision@5 | 31.1% | 45 | 31.1% | 45
MRR@5 | 1.000 | 45 | 1.000 | 45
Relevant document retrieval | 100.0% | 45 | 100.0% | 45
Gemini raw selection | — | 0 | 100.0% | 50
Answer correctness | 100.0% | 50 | 100.0% | 50
Numerical accuracy | 100.0% | 45 | 100.0% | 45
Financial calculations | 100.0% | 10 | 100.0% | 10
Citation correctness | 100.0% | 45 | 100.0% | 45
Citation completeness | 100.0% | 45 | 100.0% | 45
Unsupported input claims | 0.0% | 45 | 0.0% | 45
Correct abstentions | 100.0% | 5 | 100.0% | 5
Company/year selection | 100.0% | 50 | 100.0% | 50
All required documents retrieved | 100.0% | 20 | 100.0% | 20
Currency, unit and input consistency | 100.0% | 45 | 100.0% | 45

Scores are macro averages. Each target is a document, physical page, metric and fiscal column. Recall is recovered targets divided by required targets. Precision divides recovered targets by five, including distractors. With one or two relevant cells per question the attainable average is 31.1% on all 45 answerable cases. MRR uses the first matching cell. Document retrieval counts documents with a matching cell. Cross checks require every target document.

Exact answers require the ordered signed outputs, currency and scale, source inputs and page links, or a correct refusal. Numerical accuracy checks signed outputs on answerable cases. Calculations include the five ratios and five multi-document sums or differences. Citation correctness measures linked expected pages among cited pages. Completeness uses all expected pages. Unsupported rate checks emitted input cells against the references, not arbitrary prose. Scope requires exactly the requested evidence and no out-of-selection candidates. Missing outputs count against answer accuracy and completeness. A dash indicates no applicable observations.

## Gemini pipeline breakdown

Each case contributes once to each involved company and filing FY. Unavailable requests are grouped by the selected reports. Percentages exclude inapplicable cases.

Company | N | Recall | Precision | MRR | Docs | Raw selection | Correct | Numeric | Calc | Citation | Complete | Unsupported | Unavailable | Scope | Cross | Units
---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
Alphabet | 4 | 100.0% | 30.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | — | 100.0% | 100.0% | 0.0% | — | 100.0% | 100.0% | 100.0%
Amazon | 8 | 100.0% | 31.4% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%
Apple | 7 | 100.0% | 33.3% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%
Berkshire Hathaway | 5 | 100.0% | 32.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | — | 100.0% | 100.0% | 100.0%
Coca-Cola | 4 | 100.0% | 30.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | — | 100.0% | 100.0% | 100.0%
Costco Wholesale | 7 | 100.0% | 36.7% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%
Meta Platforms | 7 | 100.0% | 33.3% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%
NVIDIA | 5 | 100.0% | 36.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | — | 100.0% | 100.0% | 100.0%
Tesla | 6 | 100.0% | 32.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%
Walmart | 7 | 100.0% | 31.4% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | — | 100.0% | 100.0% | 100.0%

Report Year | N | Recall | Precision | MRR | Docs | Raw selection | Correct | Numeric | Calc | Citation | Complete | Unsupported | Unavailable | Scope | Cross | Units
---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
2021 | 2 | 100.0% | 20.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | — | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | — | 100.0%
2022 | 8 | 100.0% | 28.6% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | — | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%
2023 | 10 | 100.0% | 35.6% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%
2024 | 21 | 100.0% | 34.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%
2025 | 19 | 100.0% | 32.2% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0%

Category | N | Recall | Precision | MRR | Docs | Raw selection | Correct | Numeric | Calc | Citation | Complete | Unsupported | Unavailable | Scope | Cross | Units
---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
cross company | 5 | 100.0% | 40.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | — | 100.0% | 100.0% | 0.0% | — | 100.0% | 100.0% | 100.0%
direct | 10 | 100.0% | 20.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | — | 100.0% | 100.0% | 0.0% | — | 100.0% | — | 100.0%
multi document | 5 | 100.0% | 40.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | — | 100.0% | 100.0% | 100.0%
ratio | 5 | 100.0% | 40.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | — | 100.0% | — | 100.0%
statement | 10 | 100.0% | 20.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | — | 100.0% | 100.0% | 0.0% | — | 100.0% | — | 100.0%
unavailable | 5 | — | — | — | — | 100.0% | 100.0% | — | — | — | — | — | 100.0% | 100.0% | — | —
year over year | 10 | 100.0% | 40.0% | 1.000 | 100.0% | 100.0% | 100.0% | 100.0% | — | 100.0% | 100.0% | 0.0% | — | 100.0% | 100.0% | 100.0%

## Exceptions

No discrepancies on completed cases.

[Gemini traces](gemini.json) · [Local traces](local.json) · [Separate historical Berkshire 2024 benchmark](README.md). The historical 20 examples were used for tuning and have different scope and scoring. No improvement percentage between these suites is justified.
