# Financial extraction audit

## Evidence chain

1. [Approved sources](../scripts/approved.json) supplement the original library. Screening skips existing filenames and stages bounded PDF responses. Issuer names, fiscal end years and a parseable balance sheet are required before promotion. SHA-256 checks prevent duplicate content and conflicting snapshots. Ingestion records per-report status and warnings under data/ingestion.
2. PyMuPDF extracts layout-sorted text into data/pages. For the expanded annual batch, the parser looks for explicit annual columns and a stated magnitude, handles full dates, dotted leaders and aligned signed amounts, and leaves remaining prose searchable. The original CLI and upload paths also attempt ruled tables with pdfplumber. Prose uses nominal 350-token windows and 50-token overlap.
3. Document sidecars in data/metadata preserve original statement page text, parsed parents, headers, labels, comparative years, raw tokens, Decimal strings, currency, scale, source URL, page, category and review flags. Indexed passages receive provenance when loaded. The original PDF remains authoritative for physical layout. See [source manifest](expanded-library.json).
4. Exact statement headings distinguish the primary statements from repeated disclosures in notes. MD&A and notes markers provide section hints. The debt exception requires a dated total above a current-portion split. The code does not infer total debt from liabilities or long-term debt alone. The diluted EPS rule checks for decimal figures and excludes weighted-average share labels.
5. Currency comes from explicit captions or the reviewed USD catalog. Supported caption codes include USD, EUR, GBP, INR, CAD and AUD. Scales include units, thousands, millions and billions. No FX conversion is attempted. Per-share figures use individual units. No numeric value is inferred from a dash, blank or malformed grouping. A parenthesized amount is negative.
6. A balance-sheet figure is an instant. Operations and cash flows use fiscal years. Quarterly and YTD periods are recognized and excluded from annual calculations. No calendar normalization or stock-split adjustment is attempted.

## Validation and exceptions

* Each active PDF matches its index hash and metadata. The coverage script checks page bounds, parent IDs, raw statement text against fresh PDF extraction and raw numeric tokens. Token presence alone cannot prove that every column was interpreted correctly.
* Repeated identical grid headers are skipped. Adjacent statement pages with their own matching headers retain independent page provenance. A continuation missing its header remains available as text with a review flag. Arbitrary page fragments are never merged by guessing a year or scale.
* Berkshire FY2023 prints the assets grand total without a label on physical page 94. The parser verifies the two subtotals in both columns and checks that page 95 repeats the same grand totals under liabilities and equity. FY2023 has 811,206 + 258,772 = 1,069,978 USD millions. The source label explicitly indicates an inferred total. The original semantic reader still misses this lookup. The structured path has a regression test for it.
* The [coverage table](DATASET_AUDIT.md) distinguishes supported rows from gaps. Only three reports expose an accepted debt total. Free cash flow has 22 supported input pairs. Complex capex definitions, multiple share classes and disaggregated cash are intentionally conservative. Gross profit is not synthesized from incomplete cost categories.
* Warnings include unparsed numeric lines, rotated or empty pages, ambiguity and possible omitted tables. Review data/ingestion, NPZ warnings and metadata issues together. The warning count is not a count of confirmed extraction errors. No OCR is installed. Publication dates remain unknown where the publisher did not provide a verified date. PDF creation dates and reporting periods are separate fields.

## Reproduce

Run the commands in the [project README](../README.md) from the project root. The gold builder checks amounts, signs and years against physical pages independently of the financial router. Unit tests include repeated headers, missing columns, period guards, a continued balance sheet, negative values, different scales, incompatible currencies, zero denominators and absent debt.
