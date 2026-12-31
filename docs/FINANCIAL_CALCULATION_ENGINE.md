# Calculation conventions

Python Decimal evaluates inputs from one issuer, one filing, one basis and the same currency. Each average uses the current and comparative columns of that filing. Rupees are scaled to crore before arithmetic. Percentage changes use the comparative column as denominator. Missing or zero denominators yield an unavailable result. Inputs are returned with each result. The server keeps no query history.

| Measure | Formula |
|---|---|
| revenue growth | 100 × (revenue / comparative revenue − 1) |
| net profit margin | 100 × PAT / revenue |
| EBIT | PBT + finance costs |
| EBITDA | PBT + finance costs + depreciation and amortisation |
| EBIT margin | 100 × EBIT / revenue |
| EBITDA margin | 100 × EBITDA / revenue |
| gross margin | 100 × (revenue − disclosed COGS) / revenue |
| current ratio | current assets / current liabilities |
| quick ratio | (current assets − inventory) / current liabilities |
| debt to equity | (current + non-current borrowings) / equity |
| ROE | 100 × PAT / average equity |
| ROCE | 100 × EBIT / average (total assets − current liabilities) |
| working capital | current assets − current liabilities |
| inventory turnover | reported cost of goods sold / average inventory |
| receivables turnover | revenue / average current trade receivables |
| payables turnover | total purchases / average trade payables |
| cash conversion cycle | 365 × (1 / inventory turnover + 1 / receivables turnover − 1 / payables turnover) |
| free cash flow | operating cash flow − absolute cash purchases of fixed assets per cited line |
| payables | micro dues + other dues |
| operating expenses | total expenses less finance costs and D&A when included |

## Growth, changes and units

| Request | Calculation | Unit |
|---|---|---|
| growth, percentage change, yoy | 100 × (current / comparative − 1) | % |
| rupee, absolute or crore change | current − comparative | INR crore, or the named unit |
| margin change | current margin − comparative margin | percentage points |

- Both columns come from the same filing. If the company restated the earlier year, the result uses the restated figure and the answer says that it can differ from the first publication.
- Growth from a zero or negative amount has no meaning and is refused. The absolute change is still available.
- Two named years must follow each other for one growth figure. A longer range gives yearly growth, or both amounts and their difference.
- Issuer-reported EBITDA and operating EBITDA are quoted from reviewed tables, FY2024 to FY2026. They are never mixed with EBITDA calculated here.
- One crore is 100 lakh, 10 million, 0.01 billion or 10,000 thousand.

## Interpretation limits

EBIT and EBITDA here are unadjusted and can include exceptional items, other income, associates and disposal gains. Compare the inputs before using an operating interpretation. Depreciation combined with impairment is excluded. Asian Paints presents total expenses before finance costs and depreciation, so that subtotal is used directly for operating expenses. For other issuers the engine subtracts these lines where available.

For Asian Paints the alternative gross margin uses rounded net sales less material cost, divided by net sales, from the historical highlights. Indigo has explicit gross margin percentages. Both are labelled separately from the strict COGS calculation. Inventory turnover requires disclosed COGS for the direct calculation. The payables calculation uses total purchases from analytical ratios with average micro and other trade balances. It never infers purchases from consumption. Receivables turnover uses operating revenue as a sales proxy. Debt excludes leases.

If direct inputs are absent, supported turnover measures can use a cited issuer rate. The alternative cash cycle uses all three rates from one issuer, period and basis. Differing definitions or rounding can affect comparisons. Free cash flow uses the identified purchase line, whose scope can include intangible assets. A Change line under a multi-year answer is the last year less the first.

## Availability

Run `python -m evaluation.coverage` for the [full breakdown](../evaluation/coverage.json). Across 33 consolidated and 35 standalone sets, the 20 measures produce 1,066 calculations and 72 reported values. The remaining 222 combinations lack compatible inputs. The cash conversion cycle is available for 1 consolidated set.

| Measure | Previous sets | Current sets |
|---|---:|---:|
| Gross margin | 5 | 23 |
| Inventory turnover | 5 | 42 |
| Payables turnover | 4 | 31 |
| Cash conversion cycle | 4 | 31 |
| Free cash flow | 41 | 68 |
