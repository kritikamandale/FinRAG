# Query understanding

[finrag/query.py](../finrag/query.py) creates a frozen Query before searching. It retains the original request and a separately normalized representation, recognized company keys, canonical metrics, explicit years, statement categories, period type, currency and magnitude constraints, route and clarification reason. No API request is needed for classification.

Request | Interpretation
---|---
AAPL revenue in FY25 | Apple, 2025, revenue, income statement
Compare Apple's FY2024 and FY2025 revenue | Two annual columns and a calculated change for consecutive years
Compare TSLA and NVDA total assets in 2025 | Two selected issuers and balance-sheet instants
Calculate ROE | Net income, opening and closing shareholder equity
Combined revenue for Walmart and Costco | Multi-document sum over compatible periods
What factors affected revenue growth? | Explanation using source excerpts
What is management's outlook? | Narrative retrieval within a single selected report
Profit? | Ambiguous measure, request a supported metric
Revenue this year? | Request an explicit FY
MSFT revenue with only Amazon selected | Decline the company mismatch

A blank company list means the selected company scope applies. Missing fiscal years default to the selected filing FY, never the machine clock. The original question is retained for the provider. FY25 is interpreted as 2025. The parser maps issuer names, common ticker symbols and selected brand aliases. A named issuer that conflicts with the selection is rejected. A single selected filing may provide comparative years from its verified headers. Multiple filings normally use each filing's own period. Quarter and YTD requests cannot use annual values. Unsupported currency conversion, incompatible scopes and unavailable annual metrics require a refusal.

Classification is deterministic. The explicit alias list is finite. Unknown issuers without a recognizable owner phrase, complex time ranges and mixed requests can be ambiguous. Select the intended reports explicitly. Ask separately for the numerical value and a causal explanation when both require independent evidence.
