# Public dataset audit

Original library · 6 companies, 11 reports, 1,452 pages, 5,780 records, 135 tables and 1,707 row records. All originals remain in place.

Active library · 10 companies and 30 unique annual PDFs with 3,470 pages, 13,798 searchable records, 292 table parents and 4,227 row records. The 1,160 normalized statement cells include comparative years and are an additional lookup layer over these filings. Counts exclude demo, uploads, staged files and historical basic indexes.

## Fiscal coverage

Company | Indexed FY | Missing within 2021–25
---|---|---
Alphabet | 2023, 2024 | 2021, 2022, 2025
Amazon | 2022, 2023, 2024, 2025 | 2021
Apple | 2022, 2023, 2024, 2025 | 2021
Berkshire Hathaway | 2023, 2024, 2025 | 2021, 2022
Coca-Cola | 2024 | 2021, 2022, 2023, 2025
Costco Wholesale | 2021, 2022, 2023, 2024, 2025 | None
Meta Platforms | 2022, 2023, 2024 | 2021, 2025
NVIDIA | 2024, 2025 | 2021, 2022, 2023
Tesla | 2023, 2024, 2025 | 2021, 2022
Walmart | 2022, 2024, 2025 | 2021, 2023

Annual coverage varies. Tesla 2022 was set aside because of extensive exhibits. Walmart 2023 failed the layout screen. Microsoft, JPMorgan Chase, Reliance, TCS and Infosys are outside the approved catalog. Financial sector and non-US coverage remain limited. All approved reports use USD. Fiscal endpoints differ even for the same FY label.

## Statement coverage

Count of reports with at least one supported current-year row. Free cash flow uses the calculated definition. A gap can mean a different presentation, an ambiguous row or an undisclosed total.

Metric | Reports
---|---:
revenue | 30 / 30
cost of revenue | 27 / 30
gross profit | 10 / 30
operating expenses | 16 / 30
operating income | 27 / 30
net income | 30 / 30
diluted EPS | 26 / 30
total assets | 30 / 30
current assets | 27 / 30
total liabilities | 21 / 30
current liabilities | 27 / 30
total debt | 3 / 30
shareholders' equity | 28 / 30
cash and cash equivalents | 27 / 30
operating cash flow | 30 / 30
investing cash flow | 30 / 30
financing cash flow | 30 / 30
capital expenditure | 22 / 30
free cash flow | 22 / 30

## Validation

Each PDF digest matches its index and metadata. Page bounds, parent references, raw statement page text, extracted tokens and source URLs were checked. Every report has indexed records tagged for income, balance sheet, cash flow, notes and management discussion. Tags are heuristic. The original local semantic answer path reproduced the current-year asset amount and citation on 29/30 reports against the extracted statement reference. This separate smoke test does not independently validate statement parsing.

There are 1,998 extraction warnings and 64 statement review flags. Multiple warnings may refer to one page and prose may trigger numeric warnings. See the [source and gap manifest](expanded-library.json) for individual URLs, publisher metadata, hashes, coverage gaps and review items. Publication dates are left null where unverified. PDF creation time is recorded separately.
