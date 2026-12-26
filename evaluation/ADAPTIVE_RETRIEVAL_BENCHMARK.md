# Adaptive financial benchmark

The 50 [existing questions](questions.json) use selected reports. The historical [LangChain run](langchain-gemini.json), [adaptive local results](adaptive-local.json) and [fresh adaptive provider run](adaptive-live.json) share the original case and fact references. Model name and original fingerprints were checked. The current code replayed the live selections and matched the saved answers and scores.

Metric | Saved baseline | Adaptive local | Adaptive cloud
---|---:|---:|---:
precision | 31.1% | 31.1% | 31.1%
recall | 100.0% | 100.0% | 100.0%
mrr | 1.000 | 1.000 | 1.000
docs | 100.0% | 100.0% | 100.0%
correct | 100.0% | 100.0% | 100.0%
numeric | 100.0% | 100.0% | 100.0%
calculation | 100.0% | 100.0% | 100.0%
citation | 100.0% | 100.0% | 100.0%
completeness | 100.0% | 100.0% | 100.0%
unsupported | 0.0% | 0.0% | 0.0%
unavailable | 100.0% | 100.0% | 100.0%
cross | 100.0% | 100.0% | 100.0%
units | 100.0% | 100.0% | 100.0%

Recall and precision use the original evaluator on the 45 answerable cases. Each cell key includes the filing, page, metric and fiscal column. The first five positions have 70 possible distinct positives out of 225. Precision@5 cannot exceed 31.1% on unique cells. MRR measures the first match. The same 20 questions have one target and 25 have two. Unavailable cases count toward correctness and abstention only for answer assessment. See [original definitions](RAG_EVALUATION_REPORT.md). Unsupported rate measures unsupported financial inputs, not general factuality.

Context | Baseline | Adaptive
---|---:|---:
Precision@Returned | 31.1% | 100.0%
Evidence coverage | 100.0% | 100.0%
Complete input sets | 100.0% | 100.0%
Cells across 50 questions | 250 | 70
Question plus cells JSON bytes | 55,446 | 18,044
Median local ms | 0.418 | 0.363
p95 local ms | 0.762 | 0.605

JSON fell by 67.5% excluding prompt and schema. The historical baseline sent all 50 questions. The adaptive run skipped empty contexts. 45 cases sent, 47 provider attempts, 45 responses with usage metadata, 11,087 input and 1,710 output tokens. Median duration across all cases including abstentions was 1057.7 ms. Timers include retries and backoff but exclude pacing between cases. Failed requests may lack usage metadata.

Local timing repeats the previous audit design with preloaded sidecars, one warmup and 20 shuffled passes. The current median retrieval body took 0.101 ms excluding LangChain invocation and planning on requests reaching retrieval. The full local median changed by -0.055 ms. Historical runs were measured separately. Host load varies. Historical cloud latency and tokens are unavailable, so no cloud speed or cost improvement is claimed.

The baseline used a curated selection with known reports. This suite does not validate generalization, arbitrary financial queries, or narrative reasoning. The eight formulas also have separate unit and regression tests.
