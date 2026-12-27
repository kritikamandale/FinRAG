# FinRAG usability audit

## Baseline

Expert inspection of the original Next.js workspace, before implementation. The scores express design judgment, not participant ratings or a compliance certification. Scale from 1 (very poor) through 3 (acceptable) to 5 (excellent). P0 concerns financial interpretation or loss of work. P1 affects frequent tasks or blocks access. P2 improves orientation and polish.

I traced sign-in, session handling, library search, PDF upload, selection, question streaming, evidence, benchmark review and sign-out through frontend/app/page.tsx, globals.css, art.tsx, layout.tsx, components/ui/button.tsx, next.config.mjs and finrag/api.py. I inspected finance.py and rag_chain.py for the distinction between source rows and calculations. I signed into local Chrome, opened the default report at 1280 × 720, compared Apple FY2024 with FY2025, then inspected the answer and drawer at 360 × 740. Other findings below come from code inspection.

| Nielsen heuristic | Score | Evidence and problem | Impact | Recommendation | Priority |
|---|---:|---|---|---|---|
| Visibility of system status | 3 | Home uses real stream events and Cancel, but a successful empty reports array stays on Loading. Results treats an empty array as loading too. | Users wait indefinitely. | Distinguish loading, empty, partial and failed states. Announce actual events and completion. | P1 |
| Match with the real world | 3 | Upload says Indexing, library failure mentions FastAPI, hero emphasizes records. | Financial users must translate infrastructure terms. | Describe searchable reports, periods, figures and next actions. Keep IDs in evidence. | P2 |
| Control and freedom | 2 | open clears messages, draft and comparison even on reselection. Comparison changes also clear answers. | Losing work discourages exploration. | Preserve recent analyses in memory, retain drafts, enable editing and explicit clearing. | P0 |
| Consistency and standards | 3 | Sign-in shield differs from the workspace mark. Sign out and Upload use identical dashed buttons. Native selects and custom buttons lack shared focus treatment. | Consequences and active selections are hard to distinguish. | Share brand, control sizes, interaction states and action hierarchy. | P2 |
| Error prevention | 3 | Distinct public reports and maximum three additions are enforced. Company change silently falls back to the first available year. The fiscal year-end warning disappears after asking. | Users may assume equivalent periods. | Announce substituted years, retain comparison context and units. | P0 |
| Recognition over recall | 3 | Four useful prompts disappear after asking. The composer only shows a count for other reports. | Users must recall scope and syntax. | Show selected periods with each answer and offer contextual examples and help. | P1 |
| Flexibility and efficiency | 3 | Enter submits and Shift+Enter inserts a line, but neither is explained. No edit action or previous scope recovery. | Repeating a ratio across years is tedious. | Show shortcuts, editable previous questions and recent analyses. | P1 |
| Minimalist design | 2 | At 720px height the lower prompts extend below the scroll area. Art shows an unrelated rising trend. Apple comparison renders two reported values and two derived values in one text block. | Important figures compete with decoration and methodology. | Compact the report overview and separate reported tables, computed outcomes and working. | P0 |
| Error recognition and recovery | 2 | ask restores failed input but exposes arbitrary provider strings. Results calls set on non-OK JSON before rows.filter. Unmatched citation tokens render null. | Users can miss missing evidence or encounter a broken screen. | Keep unresolved references visible, offer retry or Local, validate benchmark responses. | P1 |
| Help and documentation | 2 | Mode disclosure and PDF links exist. No explanation of record versus citation, calculation scope or single-report narrative limits. | A retrieved passage may be mistaken for support. | Explain cited versus contextual records and supported questions in place. | P1 |

## Severity and accessibility

* **Critical for trust** — The same weight for reported and computed values obscures provenance. A missing citation silently disappearing conceals a verification gap. These are presentation risks. The inspection found no arithmetic defect.
* **Major** — Destructive scope switches, silent fiscal year changes, endless loading and expired-session errors can interrupt routine research. The 360px drawer remained open after Escape. Home has no focus containment or restoration. The hidden background remains keyboard reachable.
* **Minor and visual** — Repeated document labels, competing sidebar actions, the miniature decorative chart and dense small labels reduce scanning efficiency.
* **Accessibility** — The textarea suppresses its outline. The #75869b placeholder on white is below 4.5:1. Navigation and selected files rely on CSS classes. Benchmark pass status relies on icons. The spinner and smooth scroll ignore motion preferences. At 360px the comparison fit horizontally but the final calculation required scrolling. Test long inputs, focus order and reflow separately.

## Preserve

Keep local mode by default, public-only cloud and comparison, server validation, sample and private PDFs, direct physical-page links, evidence IDs, question limits, contextual suggestions, benchmark caveat and the existing eight-hour session boundary. The server supplies two status events, a text answer and evidence records. It supplies neither percent completion nor a universal structured result schema.
