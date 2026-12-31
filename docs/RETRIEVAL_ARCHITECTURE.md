# Retrieval and scope

Choose an issuer and fiscal year, then optionally add peer reports. Names and years in the question override the corresponding selection. A year range expands to individual reports. “All seven companies” selects the seven issuer identities for the requested periods. A trend without explicit dates and with a single selected report uses the five-year window. The default basis is consolidated. Ask for standalone explicitly.

Numeric questions use reviewed aliases and guarded vocabulary. The retriever filters the ledger by report and basis. Only necessary input rows are returned as evidence. The system declines unavailable periods, conflicting bases, unsupported currencies and many prediction or recommendation requests. Rule-based parsing can miss paraphrases and unfamiliar entities.

Narrative questions search one embedding matrix per selected report and combine cosine similarity, token coverage, topic phrases and section preferences. Three passages are selected for one report and one per report for comparisons. Annual review material is report-wide, so do not infer a consolidation basis for it. Completeness is limited by PDF order, terminology and retrieval depth. Report excerpts can include boilerplate and must be inspected in context.

An open explanatory question needs a recognised financial or industry topic. Phrase overlap and section preferences help prioritise discussion of drivers and effects. In cloud mode Gemini selects exact spans from these candidates. The verifier rejects invalid passage IDs, non-contiguous text and quotes shorter than 30 characters. A valid span may still be incomplete or describe a different cause. See the [accuracy audit](FINANCIAL_ACCURACY_AUDIT.md).

Words are compared by their stem, so "improving" also finds "improvement". If a subject word of the question occurs nowhere in a report, in any form or in British or American spelling, that report is not searched and the reply names the word. Ordinary question words and glossary terms are exempt.
