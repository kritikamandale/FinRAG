# FinRAG design system

Keep the navy library and three ascending bars as identity. Use blue for actions, deep teal for financial outputs and warm amber for limitations. Do not use color alone to communicate status.

| Token or pattern | Specification |
|---|---|
| Surfaces | Canvas #f6f8fb, paper #ffffff, navigation #12243b, separators #dce4ee |
| Type | Ink #17283f, secondary #50647c, action #2056cd, output #08664f, caution #85460e, error #992735 |
| Typography | Manrope headings, Inter interface and financial values, IBM Plex Mono identifiers. Sizes use rem units. Financial values use tabular numerals and normal tracking. |
| Layout | 4px base. 8–12px related controls, 16–24px panels, 24–32px section separation. Reading column up to 880px. |
| Shape | Controls 8px, panels 14px. Composer shadow 0 4px 18px #13284609. Avoid elevation on ordinary rows. |
| Buttons | Existing Button for primary submit and secondary actions. Text and icon actions for navigation, history and edit. Label icon-only actions. Use visible focus, disabled states and 40px primary targets. |
| Fields | Label native selects and search. Show the input limit near capacity. Use Enter to ask and Shift+Enter for a new line. |
| Cards | Use one composer, flat question rows and one answer region per turn. Group document metadata closely with its source. |
| Tables | Semantic headings, explicit company, fiscal period, measure, signed amount, unit and source. Stack labelled rows on narrow screens. Never derive values from display text. |
| Charts | Benchmark bars share a 0–100% baseline and have text values. Do not chart unrelated financial measures. |
| Dialogs | Native modal semantics, named heading, visible close, Escape, focus restoration and scrollable content. Use for navigation and secondary tools. |
| Status | Use polite status for streaming and completion, alert for errors, explicit text for unavailable evidence. Respect reduced motion. |

Keep original narrative wording. Treat cited rows as statement inputs, calculated lines as derived data and all other retrieved items as context. Never assert independent validation by the interface.

## Typography

The root layout self-hosts three Latin WOFF2 files through `next/font/local`. Inter and Manrope use variable weights. IBM Plex Mono loads on demand. Fontsource 6.0.0 supplied the normal Latin files from `@fontsource-variable/inter`, `@fontsource-variable/manrope` and `@fontsource/ibm-plex-mono`. Their licenses live beside the fonts under `frontend/app/fonts`.

| Role | CSS size tokens | Default sizes at 16px root |
|---|---|---|
| Report and section headings | `--type-title`, `--type-section` | 25–36px and 22px, reducing to 24px and 20px on phones |
| Reading and controls | `--type-body`, `--type-ui`, `--type-input` | 15px, 14px, 16px |
| Labels, identifiers and supporting text | `--type-label`, `--type-caption` | 13px and 12px |
| Tables, amounts and results | `--type-table`, `--type-number`, `--type-result` | 14px, 16px (18px stacked), 21–27px |

Use 400 for body text, 500 for controls, 600 for labels and amounts, and 700 for headings and primary results. Preserve the source's currency, decimal precision, scale and sign. Use the code face for technical identifiers only.

## Illustration

The sign-in and report headers share a fictional waterfront drawn in SVG. The warm sun and two pedestrians are small accents against the blue and teal skyline. Benchmarks uses a document review illustration. All three placements are static, hidden from assistive technology and independent of company data. Keep artwork out of answers, citations and calculation tables.

The primary public company selects an industry illustration from `frontend/app/industry-scenes.tsx`. Each scene uses the same 480 × 180 canvas, horizon, golden sun and navy, teal and blue palette. Keep the main subject on the right so report text remains clear. Fiscal year and comparison changes preserve the primary company’s illustration. Sign-in, sample files, uploads and unrecognized companies use the original waterfront.
