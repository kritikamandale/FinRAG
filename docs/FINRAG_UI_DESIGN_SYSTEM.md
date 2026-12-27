# FinRAG UI design system

## Audit and implementation plan

The App Router serves one client workspace at /. It switches between sign-in, a report library and research view, and benchmarks. React state holds report scope, question drafts, results and in-tab history. Session, reports, PDF, benchmark and streaming ask requests already cover the workflows. Preserve request payloads, abort and retry controls, native dialogs and keyboard composition.

The local Next font configuration already supplies the requested three families. Tailwind and global CSS mix hardcoded blue controls, white panels and competing radii. The existing report graphic maps legacy display names to scenes, so the paints issuers share a fallback. The flat library repeats each issuer, suggested questions submit immediately, and long figures wrap on narrow screens. Evidence sits below the answer. No chart library, theme switch or licensed company logo set was found.

1. Keep the route, Button primitive, authenticated workflows and data sources. Unify colours and spacing and use a single light palette.
2. Replace display-name matching with issuer configuration and original local architectural drawings. Group the library and give users a coverage overview.
3. Make examples editable. Add comparable-series graphics, scrollable results, source details and a wide-screen evidence panel.
4. Validate the light palette across viewport sizes, fallbacks, navigation and the real authenticated research path.

## Visual direction and tokens

Sign-in, the research canvas and content dialogs use a light palette regardless of system preference. No theme preference is read or saved. The header, sidebar and navigation drawer share navy #14283F with light text and teal selection indicators. Financial tables use pale blue-grey headers (#E6EDF4) with navy labels. The sign-in drawing shows a city on stacked coating samples. The report card reserves its left side for evidence metadata.

| CSS token | Light | Use |
|---|---|---|
| --navy | #14283F | Header, sidebar, drawer and table labels |
| --heading | #102137 | Page and section titles |
| --bg | #F5F7FA | Canvas |
| --paper | #FFFFFF | Composer, tables and evidence cards |
| --raised | #EDF1F5 | Hover states |
| --ink | #17263A | Primary content |
| --muted | #596779 | Supporting content |
| --line | #D5DFE8 | Separators |
| --brand | #176F6A | Selection and focus accents |
| --link | #176F6A | Links and focus outlines |
| --steel | #527A9A | Quote rules and borders |
| --subtle | #778597 | Decorative separators |

Semantic tokens are positive #2F9D78, negative #D76565, neutral #6D91B5 and warning #D7A64A. Text, signs and icons convey status. Company colours carry no performance meaning. The stronger teal #176F6A supports white text on primary actions.

The existing next/font/local stack loads Manrope 600–700 for headings, Inter 400–600 for controls and prose, and IBM Plex Mono 400 for figures, fiscal years and identifiers. Page headings use 28–32 px, sections 20–22 px, card labels 15–16 px, body 14–15 px, tables 14 px and supporting labels 11–13 px. Mobile report titles use 22 px. Financial numbers use tabular figures. Spacing tokens --s1 to --s8 correspond to 4, 8, 12, 16, 24, 32, 40 and 48 px. Inputs and buttons use 8 px corners and panels use 10–12 px corners.

## Company assets

Each row is a FinRAG illustration and palette choice. No verified, licensed logo files were included in the project. All identities use text marks. The supplied attachment contained the written card specification only. The drawings use an original geometric style with a common 600 × 260 view box. The report and overview use the same asset per issuer. Background images are decorative and hidden from accessibility APIs. If a request fails, the two-colour surface, initials, name and links remain usable.

| Stable ID | Identity | Accents | Local artwork |
|---|---|---|---|
| asian | Asian Paints · AP | #bf9aed / #eaac72 | [Urban skyline](../frontend/public/assets/companies/asian/report.svg) |
| berger | Berger Paints · BP | #77bcec / #e29a81 | [Arched facade](../frontend/public/assets/companies/berger/report.svg) |
| nerolac | Kansai Nerolac · KN | #ee9686 / #81bdc4 | [Industrial tanks](../frontend/public/assets/companies/nerolac/report.svg) |
| indigo | Indigo Paints · IP | #8bafff / #b0a2ee | [Stepped terraces](../frontend/public/assets/companies/indigo/report.svg) |
| akzo | Akzo Nobel India · AN | #66b9df / #92dad5 | [Coating frames](../frontend/public/assets/companies/akzo/report.svg) |
| shalimar | Shalimar Paints · SP | #e5aa80 / #edcb8e | [Heritage clock tower](../frontend/public/assets/companies/shalimar/report.svg) |
| sirca | Sirca Paints · SI | #df9e82 / #d4b282 | [Timber interior](../frontend/public/assets/companies/sirca/report.svg) |

The akzo issuer continues to use the same asset after its name change. JSW Dulux filings use JD. The card uses the legal name returned by the catalog. The overview selects the most recent available fiscal year per issuer. The date shown is the latest disclosure in the available library. The API has no indexing timestamp. Searchable records are indexed chunks.

## Components and files changed in this refinement

All views are states of the existing App Router route `/`.

| File under frontend | Responsibility |
|---|---|
| app/page.tsx | Home, sign-in, group navigation, search, selectors, analysis history, modal and drawer, composer, editable examples, loading and recovery, benchmark view |
| app/company.tsx | Identity mapping, Mark, CompanyReportCard, Overview and coverage metrics |
| app/atlas.tsx | Original sign-in drawing |
| app/answer.tsx | Answer, financial table, full response disclosure, methodology, Evidence and source cards |
| app/chart.tsx | FinancialChart and financial number formatting |
| app/report-link.ts | Shared PDF path builder |
| app/globals.css | Theme, Button overrides, layout, controls, accessible states, breakpoints and motion |
| public/assets/companies/&lt;id&gt;/report.svg | Seven local SVGs listed above |
| e2e/design.spec.ts | Browser regression checks and screenshots |

This document is `docs/FINRAG_UI_DESIGN_SYSTEM.md`. No package changes, backend changes or API changes are required. The old generic scene files are no longer imported by the application.

## General report comparison

When multiple reports are selected, the composer recognises general requests such as “compare financial reports” and the spelling “compair financial reports”. It requests revenue, revenue growth, net profit margin and current ratio using the existing API. The original question and expanded request appear together. The comparison table groups returned figures by financial metric and report, with per-value page links. Missing results remain unavailable. With just one selection, the composer preserves the question and focuses the report selector. Explicit metric questions pass through unchanged.

## Chart and evidence conventions

A single issuer's consecutive fiscal years use a line unless the metric is working capital. Comparisons use bars grouped by fiscal year. Axis labels, zero baseline, numbered series, native point titles and the matching financial table preserve meaning without colour. Teal, blue, terracotta and sand lead the series palette. Chart coordinates use returned numbers. The table retains two to four decimals for readability and the full response preserves server formatting.

Missing inputs, inconsistent units or formulas, incomplete grids, comparability warnings, nonconsecutive periods and multiple metrics suppress charts. The application does not infer expense composition or provide an unsupported stacked breakdown. Expand methodology for reported inputs and formulas. The evidence panel distinguishes cited records and additional context. Only source links with matching report and page identifiers are activated in answer text.

## Responsive and accessibility rules

At 1280 px and above the optional evidence panel shares the viewport with research. Inline disclosures work at every size. At 960 px and below a dialog drawer replaces the sidebar. Container queries at 840 and 665 px reflow the report card, selectors and question grid independently of the evidence panel. Tables and charts have keyboard-focusable local scroll regions. Small screens retain the two report links and concise issuer marks.

Native selects, labelled inputs, dialog dismissal and focus return, visible outlines, reduced motion, textual alerts, retry, cancel and live status messages support keyboard and assistive technology use. Enter submits and Shift+Enter inserts a newline. History, recent views and drafts remain in memory for the tab. No new analytics or persistence of financial questions was added.

## Verification

- ESLint and the Next.js production build passed. The isolated Playwright suite passed all six Chrome tests. Run `npm --prefix frontend run lint`, `npm --prefix frontend run build` and `python -m scripts.browser_test` from the prepared environment.
- The authenticated run exercised sign-in, all seven issuer switches, local SVG decoding, source URL presence, authenticated PDF requests, overview navigation, light-only rendering with a dark system preference, editable examples, Help dismissal, benchmark expansion, history restoration, a seven-company bar chart, a multi-year line chart, the source panel, a narrative query and sign-out. No unexpected console or page errors were recorded in the main navigation scenario. The initial unauthenticated 401 is expected.
- All seven card heights matched within each width at 1440, 1024, 820, 390 and 320 px. Tests also exercised in-page table scrolling layout and evidence expansion at 1280 and 390 px. Mocked responses covered the empty library, delayed loading, blocked artwork, missing logo fallback, service error and retry. The local homepage and an illustration returned 200 after the frontend restart. The protected reports route returned 401 while signed out.
- Limitations include Chrome-only automation, no formal WCAG certification or screen-reader audit, no new live Gemini call and no external issuer-site availability test. Original-source actions use catalog URLs. PDF page navigation depends on viewer support. Sidebar groups and wide tables may require scrolling. Browser screenshots are temporary test artifacts in data/browser-results.
