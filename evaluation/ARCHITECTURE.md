# FinRAG architecture

The [LangChain integration guide](../LANGCHAIN_INTEGRATION.md) documents the current orchestration and provider implementation. The data flow and financial definitions below still apply.

The workstation runs Next.js and React on port 3000. Next rewrites /api requests to FastAPI on loopback port 8000. REST serves the report catalog, PDFs, uploads and historical benchmark. POST /api/ask streams status, answer or failure events. Cloud requests use GEMINI_API_KEY and GEMINI_MODEL from the environment. No key is sent to the browser.

```mermaid
flowchart TD
  A[Reviewed public PDF] --> B[Page text and SHA-256]
  B --> C[Annual tables and prose]
  C --> D[BGE ONNX vectors in NPZ]
  B --> E[Statement metadata and normalized cells]
  F[Company and FY selection] --> G[Load chosen snapshots]
  D --> G
  E --> G
  G --> H{Recognized annual metric?}
  H -->|Yes| I[Match document, metric and period]
  I --> J[Optional Gemini selection of signed cells]
  J --> K[Validate inputs and calculate in Python]
  H -->|Single report prose| L[FAISS plus lexical and scope adjustments]
  L --> M[Local extract or Gemini claims]
  K --> N[Answer with PDF links or abstain]
  M --> N
```

## Storage and routing

* The existing CLI and upload workflow still use PyMuPDF, pdfplumber, table parents and page-local chunks. Uploaded PDFs stay local unless cloud answering is selected. Uploads lack vetted issuer metadata and are excluded from the cross-report picker.
* Public filings have separate compressed vectors and metadata. The encoder is the existing quantized BGE small English model, with normalized 384-dimensional vectors. Report reconstructs FAISS IndexFlatIP in memory, attaches metadata by PDF digest and caches active snapshots. Changing an index or metadata timestamp invalidates its API cache entry. A missing sidecar leaves the original single-report reader available.
* The UI posts one report ID plus up to three distinct comparison IDs. The server resolves IDs through the catalog. The original berkshire ID maps to berkshire-2024.pdf. Repeated page numbers in different documents remain separate. PDF links use physical page numbers.
* The structured path recognizes common annual metric aliases. It ranks candidate cells by selected document, exact metric and fiscal distance. Exact matches must be unique. A single filing may supply explicitly requested comparative columns. Multiple reports normally use each report’s own FY. No global search selects issuers automatically. Checks for company names and unsupported modifiers are heuristic.
* In cloud mode Gemini chooses IDs and copies signed amounts. The server requires all requested inputs and rejects substitutions. Local mode resolves cells directly. A financial question without sufficient inputs returns insufficient evidence. Other single-report questions use existing hybrid retrieval with duplicate passages removed. Free-form comparisons across multiple narratives remain unsupported.
* LangChain coordinates scope checks, document retrieval, prompt rendering and Gemini calls. The statement parser, deterministic arithmetic, FAISS persistence and API response contracts remain application code.

## Arithmetic

Use Decimal and normalize monetary scales before division. Preserve the original figures, signs, units and page references alongside results. The calculator rejects incomplete, incompatible and zero-denominator inputs. Percentages and multiples round to two decimals. Consolidated net income may include minority interests. ROE is withheld for known scope conflicts.

Calculation | Definition
---|---
Revenue growth | 100 × (current revenue − prior revenue) / prior revenue
Net profit margin | 100 × net income / revenue
Gross profit margin | 100 × reported gross profit / revenue
Operating margin | 100 × operating income / revenue
Current ratio | Current assets / current liabilities
Debt to equity | Explicit total debt / closing shareholders’ equity
Return on equity | 100 × net income / mean of opening and closing equity
Free cash flow | Operating cash flow − absolute cash capital expenditure

The free cash flow definition is a project convention. It may differ from issuer-specific adjusted measures. Combined totals are simple sums of same-FY inputs from different issuers, with no intercompany eliminations. Differences are absolute and identify the higher figure. Fiscal end dates can differ.
