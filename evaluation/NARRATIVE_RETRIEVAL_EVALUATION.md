# Narrative retrieval evaluation

The [30 cases](narrative-questions.json) cover four issuers. They contain 27 answerable requests with 30 manually selected passages, including three two-section questions. Three negative probes name fictional projects or products. Their phrases were checked for absence in the selected reports. Each positive excerpt was verified in the physical PDF and indexed text. Alternative chunk IDs for overlap count as one target.

The cases informed clause handling and ranking changes. This is a development regression set. Reference excerpts are intentionally narrow and do not cover every valid paraphrase or alternate page.

Mode | P@5 | R@5 | MRR | Full retrieval | P@returned | Coverage | Correct | Citation | Cite coverage | Unsupported | Abstention
---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
dense | 20.0% | 88.9% | 0.696 | 88.9% | 20.7% | 88.9% | 20.0% | 27.6% | 25.9% | 3.4% | 0.0%
keyword | 22.2% | 100.0% | 0.933 | 100.0% | 23.0% | 100.0% | 43.3% | 44.4% | 40.7% | 0.0% | 100.0%
hybrid | 13.3% | 59.3% | 0.423 | 55.6% | 13.3% | 59.3% | 20.0% | 22.2% | 20.4% | 18.5% | 33.3%
adaptive | 22.2% | 100.0% | 0.981 | 100.0% | 96.3% | 96.3% | 96.7% | 96.3% | 96.3% | 0.0% | 100.0%
live | 22.2% | 100.0% | 0.981 | 100.0% | 96.3% | 96.3% | 96.7% | 96.3% | 96.3% | 0.0% | 100.0%

Dense uses raw FAISS. Keyword uses the sentence index alone. Hybrid is the preserved pre-adaptive ReportRetriever plus local reader forced down the narrative path. All three use the original local reader. Adaptive uses the new ranker and local extracts. Live uses the same adaptive passages with Gemini ID and page selection. The original hybrid row is a controlled narrative component baseline, not a prior end-to-end cloud run.

Retrieval credits unique gold passage groups by ID, page and normalized excerpt. Precision divides by five. Recall divides by required groups. Full retrieval requires every group. MRR uses the first matching rank. Precision at returned depth measures the fraction of offered text records containing an annotated excerpt. Coverage measures the fraction of required passages surviving context selection. These retrieval measures exclude the three negative probes.

Answer correctness requires every annotated excerpt on a line citing the required page and no extra cited pages, or an explicit abstention on a negative probe. Citation precision measures credited pages among emitted pages. Completeness measures credited pages among required pages. Unsupported is a text-containment proxy on emitted lines and may reject reformatted table answers. It does not prove entailment. Numerical accuracy is not applicable to the narrative set. Percentages macro-average applicable cases.

Mode | Median retrieval ms | Median response ms | Context items | Text characters | Serialized text bytes
---|---:|---:|---:|---:|---:
dense | 14.16 | 14.70 | 150 | 268,693 | 277,134
keyword | 2.31 | 2.89 | 135 | 272,879 | 280,606
hybrid | 20.44 | 20.80 | 150 | 178,261 | 182,924
adaptive | 30.69 | 35.80 | 30 | 5,581 | 5,712
live | 22.24 | 1105.56 | 30 | 5,581 | 5,712

All modes use preloaded report objects. Adaptive response time is a separate LCEL invocation after inspecting the rankings. The lexical cache can be warm. Baselines time ranking and reading directly. Text bytes exclude model instructions and record metadata. 27 cases sent, 31 provider attempts, 27 responses with usage metadata, 4,254 input and 687 output tokens. Median duration across all cases including abstentions was 1105.6 ms. Timers include retries and backoff but exclude pacing between cases. Failed requests may lack usage metadata.

Category | Cases | Hybrid local correct | Adaptive local correct | Adaptive cloud correct
---|---:|---:|---:|---:
management discussion | 3 | 0 | 3 | 3
revenue drivers | 3 | 1 | 3 | 3
operating expenses | 3 | 1 | 3 | 3
risk factors | 3 | 1 | 3 | 3
multi-section | 3 | 0 | 3 | 3
business strategy | 3 | 0 | 3 | 3
competitive positioning | 3 | 1 | 3 | 3
future outlook | 3 | 1 | 2 | 2
significant events | 3 | 0 | 3 | 3
unavailable | 3 | 1 | 3 | 3

## Exceptions

adaptive failed case IDs · [16]
live failed case IDs · [16]

Case 16 references Amazon FY2024 page 33. Page 38 gives a less specific hiring and infrastructure explanation. The strict reference scorer does not award credit for that alternate passage. The initial prefix-copy pilot was stopped after five cases because exact opening-word validation led to refusals. The separate final run checks ID and page and renders original evidence only. No pilot responses are included in the final scores.

Inspect [hybrid](narrative-hybrid.json), [local](narrative-adaptive.json) and [live](narrative-live.json) traces for answer text, retrieved IDs, selected passages and timings. Independent annotation and unseen reports are needed before making broader claims.
