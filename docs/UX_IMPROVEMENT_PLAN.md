# FinRAG workspace plan

## Journey and hierarchy

1. Sign in with the existing account. Distinguish a failed connection from invalid credentials.
2. Start in Workspace. Keep Benchmarks separate from live analysis. Use the persistent library for search, uploads and report switching. Surface session-only recent analyses on demand.
3. Confirm company and fiscal year, optionally add up to three distinct public reports, then type a question or run a suggested question. Keep Local as the default. Explain what leaves the machine before Gemini submission.
4. Follow the actual stream. Let users stop waiting and revise a question. Preserve each question with its mode and scope.
5. Scan the result, inspect the underlying figures, expand evidence and open the cited PDF page. Return to an earlier analysis without saving private text to disk.

## Incremental changes

| Surface | Implementation and acceptance criteria |
|---|---|
| Shell and sign-in | Retain Home, Next rewrites, shadcn Button and Lucide. Share the mark and focus styles. Use a labelled, keyboard-contained mobile drawer. |
| Library | Show counts, reset search, active report, upload constraints and distinct sign-out action. Handle zero results independently of loading. |
| Workspace | Replace decorative trend with compact report metadata and source links. Put the composer high on the initial screen and keep it reachable below results. Group examples by task. |
| Scope | Show available years only and announce any fallback. Keep comparison chips removable. Explain fiscal year-end differences and single-report narrative scope. |
| Answer | Use a separate presentation component. Recognize only known full financial lines, show exact results and formulas, retain unfamiliar prose. Never infer numbers from excerpts. |
| Evidence | Match report, cited flag and page before linking. Separate contextual records, show comparative periods and keep record IDs available. Show unmatched references plainly. |
| Benchmarks | Keep historical percentages and tuning caveat. Add text outcomes and explicit retry, empty and expired states. |
| Recovery | Keep failed questions editable. Offer local fallback after cloud failure. Keep recent results in bounded page memory and allow clearing. |

## Responsive and verification strategy

Keep the sidebar on wider screens. Below 801px move navigation to a modal drawer. Wrap scope controls and stack suggested questions on phones. Reflow financial rows with visible labels at narrow widths. Keep each figure beside its period, unit and source. Use the existing benchmark bars for the common percentage scale. Financial comparisons use tables because the API cannot guarantee comparable scales for a general chart.

Check the existing Python suite, lint, production build and isolated Playwright harness. Exercise real Apple calculations, cross-company and cross-year comparisons, narrative evidence, abstention and PDF destinations. Add browser checks for recovery, narrow screens, keyboard routes and controlled failure responses. Verify no change to backend code, storage, data contracts or dependencies. Live Gemini calls consume quota and are excluded from automated checks.
