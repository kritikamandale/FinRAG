# Reproducible annual report ingestion

Run the commands in README from the project root. scripts/paints.json contains the approved download URLs. scripts/pinned.json stores SHA-256 values for the reviewed versions. scripts/filings.json associates the reporting years with official NSE entries. Duplicate downloads are skipped when the URL and file hash match.

The download stage rejects HTTP failures, non-PDF responses, missing trailers and changed hashes. Extraction rechecks identity, encryption and minimum length. The ledger checks legal name, year, financial headings and duplicate hashes. The layout reader splits wide spreads into sides while preserving one-based PDF page numbers. It reads narrative blocks in PDF order and reconstructs statement rows by vertical coordinates. Across 9,077 PDF pages, 21 page sides had no extracted words. No OCR or invented text was added.

For a new report, inspect the issuer link, entity, dates, columns, currency and basis before pinning it. Update the register, pins, filing dates and statement positions in finrag/sectors.py together. Verify each resulting statement and run the tests before restarting. The current anchors are specific to these PDF versions. Rebuild offline and restart the single worker to refresh cached indexes. An interrupted build can leave an incomplete set. Do not promote it until verification succeeds.
