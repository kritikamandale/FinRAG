# Read-only baseline before adaptive retrieval

The runtime catalog and saved fingerprints agreed on 30 public reports, 10 companies, 3,470 pages, 13,798 rows and prose records, 292 parent tables and 4,227 indexed table rows. All 30 NPZ digests matched the pre-LangChain snapshot. All 50 question and source fingerprints matched. The public catalog excludes uploads and demo files.

FastAPI resolves selected catalog IDs and streams responses. LCEL checks sidecar identity and dispatches to finance.financial or the single-report reader. The financial function combines alias detection, year parsing, formula planning, scope guards, selection and rendering. StatementRetriever ranks by filing, metric, year distance and requested order. Five cells are supplied even for a single input. Company and annual guards may execute too late to avoid an unnecessary provider call. Arithmetic uses Decimal and requires specific compatible inputs. Preserve these checks, table parents and unit metadata.

ReportRetriever wraps BGE, FAISS, lexical label adjustments and exact page/text deduplication. The fallback reader uses a local extractor or a shared Gemini client with evidence IDs and numeric token checks. Page-based source marking may mark more records than the generator used. Causal questions containing a metric may be misclassified. The financial scorer uses five fixed slots, and its unavailable cases have no precision denominator. The [prior experiment](retrieval-audit/README.md) had no independently judged prose retrieval set.

## Change plan

Extract deterministic intent and preserve selected-report boundaries. Retain raw ranked alternatives for inspection. Apply validated metadata selection before cloud transmission, with all required keys or a refusal. Preserve calculation order, signed values and record provenance. Add record-level passage verification and a separate grounded narrative suite. Compare original and adaptive behavior separately. Check alias ambiguity, unsupported units and periods, duplicated rows, unavailable cases, three-input ROE, historical traces, browser behavior and index hashes. Do not tune the embedding model or rebuild the library.
