# Financial explainability

> Historical baseline before the approved changes. Read the [Phase 8 implementation, retest and remaining risks](PHASE8_COMPARISON.md) for current status.

**Decision — preserve the calculator. Fix scope detection and evidence presentation before shared use.** Across 40 independent financial questions, the Local route returned 37 fully correct answers with all 61 required inputs for those answers. Three supported requests failed before successful numerical rendering. There were 64 expected cells overall. The tests did not cover every supported calculation.

## Reading the evidence

[Question-by-question review](independent/REVIEW.md) pairs each original prompt with source rows, substitutions, expected results, actual answers, cited IDs and pages. The [Local ledger](independent/local-ledger.json) and [Gemini ledger](independent/gemini-ledger.json) keep expected PDF evidence distinct from cited application records, including failed cases. Only verified rows qualify as successful. The ledgers supplement this audit and do not change the interface.

Reported numbers are individual USD for diluted EPS and USD millions for other source cells. Parentheses indicate negative values. The document year identifies the filing. The year on each operand identifies the requested column, which can be earlier. Comparisons use labeled fiscal years, whose end dates can differ between issuers. Sums are mathematical comparisons without consolidation or elimination adjustments.

Derived figures were independently recomputed from the signed source amounts using Decimal. The display rounds ratios to two places. Percentage margins divide the named profit by revenue and multiply by 100. Return on equity uses the mean of opening and closing equity. Combined totals add signed inputs, and gaps take the absolute difference. The app labels calculations and lists source rows, but does not always render a full numerical substitution.

| Case | Reported inputs | Independent calculation |
|---|---|---|
| Q27 | Costco FY2025 current assets 38,380 and current liabilities 37,108, Costco 2025 p. 43 | 38,380 / 37,108 = 1.03× |
| Q31 | Meta FY2023 net income 39,098, Meta 2023 p. 92. Closing 153,168 and opening 125,713 in equity on p. 91 | 100 × 39,098 / ((153,168 + 125,713) / 2) = 28.04% |
| Q37 | Meta FY2023 operating cash flow 71,113 p. 95 and Apple FY2023 110,543 p. 35 | Absolute gap = 110,543 − 71,113 = 39,430 USD millions |
| Q40 | Tesla FY2024 financing cash flow 3,853 p. 55 and Coca-Cola FY2024 (6,910) p. 67 | 3,853 + (−6,910) = −3,057 USD millions |

## Failures and risk

- **High** — Q78 and Q79 requested per-query and per-view metrics. Alphabet FY2024 income from operations of 112,390 USD millions on p. 58 and Meta FY2023 net income of 39,098 USD millions on p. 92 are real totals. Neither supplies the requested denominator. Reject unsupported ratios before selection.
- **High** — Q57 asked about private-label sales penetration. Costco FY2025 p. 41 reports total revenue of 275,235 USD millions. That cell cannot establish a penetration trend. The outlook is on p. 14.
- **High** — Q14 used a possessive form of stockholders' equity. Local returned balance-sheet fragments and omitted Tesla FY2024 equity of 72,913 USD millions on p. 51. The stitched extract also failed a contiguous PDF text check. Require the labeled cell and year or abstain.
- **Medium** — Q13 asked for financing activities using statement wording. The system declined despite Meta FY2023 p. 95 showing (19,500) USD millions.
- **Medium** — Q10 asked for USD billions. The application explicitly excludes this output request. Alphabet FY2024 p. 57 shows liabilities of 125,172 USD millions, equivalent to 125.172 USD billions. The independent result is a conversion, not an app answer. A separate synthetic equivalent-scale test passed.

These are audit calculations and source observations. The financial model selector supplies IDs and values, while Python performs arithmetic. Public narrative output quotes passages and may contain management expectations. No forecast is treated as a reported outcome. The generic upload route permits generated wording and requires separate review. Keep reported, calculated and explanatory material visibly distinct.

See [benchmark](INDEPENDENT_BENCHMARK_REPORT.md) for provider-inclusive accuracy and [recovery](RELIABILITY_TEST_REPORT.md) for currency, zero-denominator and conflicting-input checks.
