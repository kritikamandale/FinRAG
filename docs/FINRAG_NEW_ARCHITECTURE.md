# FinRAG research architecture

The Next.js workspace sends an authenticated question and report IDs to FastAPI. The server validates the request and runs the same LCEL chain as the CLI. Streaming events carry progress, a structured result or a bounded failure message. The original PDFs are served through authenticated, allowlisted routes.

## Offline preparation

Issuer register → pinned PDF → PyMuPDF layout pages → anchored statement rows and section passages → local ONNX BGE → one embedding matrix per report. A per-report JSON ledger under data/paints/facts supports keyed reads across the small corpus. The catalog binds row and page files to hashes. No separate database service is required.

## Online research

The numeric route selects source rows and applies Decimal formulas. The narrative route blends full-passage lexical matches with dense similarity. Optional Gemini selects verbatim excerpts from retrieved passages. A final validator checks source membership and page text. Browser tables expose comparative inputs, original scales and PDF links. The server never consults the evaluation labels when answering.

Vector search is exact and runs in NumPy over memory-mapped matrices. Run one API worker. Authentication sessions, admission limits and quotas are in memory. A restart invalidates sessions. Access controls do not constitute a public deployment review.
