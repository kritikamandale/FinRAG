# Calculation conventions

Python Decimal evaluates inputs from one issuer, one filing, one basis and the same currency. Each average uses the current and comparative columns of that filing. Rupees are scaled to crore before arithmetic. Percentage changes use the comparative column as denominator. Missing or zero denominators yield an unavailable result. Inputs are returned with each result and held in the browser turn. There is no persistent query history.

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

## Interpretation limits

EBIT and EBITDA here are unadjusted and can include exceptional items, other income, associates and disposal gains. Compare the inputs before using an operating interpretation. Depreciation combined with impairment is excluded. Asian Paints presents total expenses before finance costs and depreciation, so that subtotal is used directly for operating expenses. For other issuers the engine subtracts these lines where available.

For Asian Paints the alternative gross margin uses rounded net sales less material cost, divided by net sales, from the historical highlights. Indigo has explicit gross margin percentages. Both are labelled separately from the strict COGS calculation. Inventory turnover requires disclosed COGS for the direct calculation. The payables calculation uses total purchases from analytical ratios with average micro and other trade balances. It never infers purchases from consumption. Receivables turnover uses operating revenue as a sales proxy. Debt excludes leases.

If direct inputs are absent, supported turnover measures can use a cited issuer rate. The alternative cash cycle uses all three rates from one issuer, period and basis. Differing definitions or rounding can affect comparisons. Free cash flow uses the identified purchase line, whose scope can include intangible assets. Changes use last available less first available in the selected range. Margin differences use percentage points.

## Availability

Run `python -m evaluation.coverage` for the [full breakdown](../evaluation/coverage.json). Across 33 consolidated and 35 standalone sets, the 20 measures produce 1,039 calculations and 72 reported values, up from [975 available results](../evaluation/coverage_baseline.json). The remaining 249 combinations lack compatible inputs. Only one cash cycle is available on a consolidated basis.

| Measure | Previous sets | Current sets |
|---|---:|---:|
| Gross margin | 5 | 23 |
| Inventory turnover | 5 | 42 |
| Payables turnover | 4 | 31 |
| Cash conversion cycle | 4 | 31 |
| Free cash flow | 41 | 68 |
