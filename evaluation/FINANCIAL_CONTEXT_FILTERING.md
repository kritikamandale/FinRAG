# Financial context filtering

The statement retriever takes the planner's required tuples of filing, metric and fiscal column. It preserves the original ranking tuple for every candidate, including those excluded from the model. There is no arbitrary two-cell limit.

1. Check company selection and filing provenance. Determine exactly which filing supplies each operand.
2. Match metric and fiscal column using normalized annual labels while preserving the printed source label.
3. Require the corresponding statement class. The explicit debt-note total is an exception to the balance-sheet category.
4. Check annual or instant period type and original year header.
5. Require a known scale, report currency and matching explicit currency or unit request. Preserve individual per-share units. Compare the parsed signed amount with the original token. Verify the physical table page, header and available token text.
6. Drop exact copies. Reject conflicting records and missing required keys. Withhold incomplete results rather than filling from unrelated columns. Only complete financial contexts can be sent to Gemini.

## Evidence depth

Direct facts need one cell. Two-year or two-company comparisons need each referenced amount. Growth uses current and previous revenue. Current ratio, gross margin, operating margin, net margin, free cash flow and debt to equity require two inputs per period. ROE requires three. Arithmetic remains in [finance.py](../finrag/finance.py) using Decimal. See the [formula definitions](ARCHITECTURE.md). Zero denominators, missing debt and incompatible equity scope prevent calculation. Model output must match the expected ID set and signed amounts. The server appends page references and renders all inputs.

## Debugging

The Python financial result exposes debug.plan, debug.needs where planned, debug.alternatives and debug.reason. Each alternative includes its filing/metric/year key, original page, parent and row, raw input, ranking tuple and decision. Lower tuples rank first. The SSE response omits rejected alternatives. Only selected sources carry UI citation links. The raw snapshot and page text remain available to inspect alternative presentations.

Precision@5 keeps its original denominator. Precision@Returned and complete input coverage measure the smaller context independently. Repeated copies of the same financial disclosure in different filings are not interchangeable. The requested report's comparative column may differ from the original after restatements or share splits.

The source tables are machine extracted and can contain upstream parsing errors. No rule converts an unsupported quarter to an annual value or estimates total debt from total liabilities. An unresolved request should be checked against the PDF.
