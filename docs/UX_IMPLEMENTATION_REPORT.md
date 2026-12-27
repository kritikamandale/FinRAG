# FinRAG UX implementation report

## What changed

| Baseline problem | Implemented change | How to verify |
|---|---|---|
| Composer below suggestions and decorative trend | A compact report heading, linked PDF and original source lead directly into the question form. The initial suggestions follow it. | At 1280 × 720, open Berkshire FY2024 and check all four examples. |
| Report switches discard work | Recent analyses stores up to ten previous scopes and drafts in React memory. New chat resets the active comparison. Edit question returns text to the composer. | Ask a question, change year, reopen from the clock icon, then clear history. Restored work defaults to Local. |
| Hidden year fallback and ambiguous comparison context | Native labelled selectors list available years. A fallback notice identifies an unavailable period. Comparison chips can be removed. Answer headings name the active reports. | Change company and add another public filing. Each turn identifies its own mode. |
| Unstructured numeric output | A presentation component recognizes complete annual statement rows, preserves signs and units, and separates computed results, formulas and expandable substitutions. | Ask Apple FY2025 for free cash flow. Match the amount, both cited inputs and substitution to the response. |
| Cited and uncited evidence mixed together | Cited rows precede additional matches. Links require a cited record for the report and page. Unresolved markers remain visible. | Expand Evidence, check PDF filename, physical page, excerpt, comparative period and record ID when supplied. |
| Generic recovery | Library, empty search, failed upload, timeouts, provider failure and benchmark errors have specific states. Retry preserves text. Switching from Gemini to Local requires an explicit action. | Try an unsupported fiscal year, a bad upload or a failed request. |
| Navigation and accessibility | Shared mark, labelled controls, keyboard dialogs, focus return, live status, visible benchmark outcomes, reduced motion and mobile financial rows. | Use Tab, Shift+Tab, Enter and Escape. Inspect at narrow widths. |

## Boundaries

No changes to Python, storage, LLM selection, arithmetic, retrieval, API contracts, dependencies or authentication. The frontend renders the server's answer text and records. Unsupported line formats keep their original text. Financial comparisons have no additional chart or browser-generated percentage. The benchmark view retains its historical baseline bars. Cancelling stops the browser waiting. The server may finish its work.

History is local to the mounted page and is lost on reload or sign-out. Clear history removes previous entries, leaving the active analysis intact. Use New chat followed by Clear history to discard both. No credential or report content is written to browser storage by the redesign.

## Verification scope

The browser suite uses the existing isolated FastAPI and Next.js harness with a temporary account. It checks cross-company and cross-year figures, PDF destinations, narrative passages, current ratio, unsupported years, benchmark navigation, calculation steps, editing, history, keyboard focus, responsive overflow, search, upload and sign-out. Provider failure, throttling, empty library and delayed response are simulated. No live cloud request is required.

Chrome checks cover desktop, tablet and mobile viewport sizes. No physical-device, screen-reader or participant study was performed. These checks do not establish WCAG certification.

| Check | Final result |
|---|---|
| Python pytest | 77 passed, 4 opt-in Gemini calls skipped |
| Next.js production and isolated builds | Passed, including TypeScript |
| ESLint and git diff --check | Passed |
| Isolated Playwright with Chrome | 7 passed. Initial focus restoration and header scrolling issues fixed and retested. |
| Reflow | Checked 1280 × 720 and 1024, 820, 768, 390 and 320px widths. No horizontal overflow detected in the tested financial result, header or composer. |
| Local restart | Frontend returned HTTP 200 with the new history control. Sign-in and all 31 report entries were available through the proxy. |
