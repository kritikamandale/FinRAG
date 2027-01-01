# Final project audit

31 December 2026. This audit compares the earlier reports with the source code, and lists what was changed as a result.

## Architecture

FinRAG is one Python process. FastAPI serves the endpoints. A closed grammar turns a figures question into ledger lookups and decimal arithmetic. Commentary questions search BGE embeddings with FAISS. Gemini is optional and can only pick exact quotations. On Hugging Face, a small Gradio file starts the same FastAPI app. See [architecture](FINRAG_NEW_ARCHITECTURE.md).

| Component | State |
|---|---|
| 35 annual reports, 7 companies, FY2022 to FY2026 | All kept. Every PDF matches its pinned SHA-256 |
| Ledger | 3,478 rows, each checked against its page |
| Passages and embeddings | 24,112, one vector each |
| Endpoints | 10 paths, documented at `/docs` |
| Accounts | Login keys stored as SHA-256 digests |

## Earlier claims, checked

| Claim | Finding |
|---|---|
| 210 tests passed | Reproduced. Some covered old modules that nothing used |
| 1,944 of 1,944 growth and change figures are right | Reproduced. The check covered growth and change only, and took the engine's reading of the question as given |
| 27 of 28 narrative questions pass | **Too optimistic.** On 20 new questions the same code scored 14 |
| Follow-ups keep the operation | **Wrong.** "And its percentage growth?" returned the plain amount |
| An unknown word is refused | True for words, **wrong for numbers.** "PAT FY'25" returned FY2026 |
| Ten modules are unused | True. All ten were removed |
| 2.7 GB of old folders | 1.83 GB removed, another 354 MB (`snapshot.zip`) removed on 1 January 2027. The rest of the estimate was the data in use |
| Image of about 448 MB | It was an estimate. The Space is 576 MB, measured |
| Hugging Face needs a paid plan | **Incomplete.** Docker Spaces do. A free account can run two Gradio Spaces on ZeroGPU |

## Problems found and fixed

| # | Severity | Problem | Fix |
|---|---|---|---|
| 1 | Critical | `FY'25`, `FY-25`, `fiscal 25`, `'25` and similar forms gave the latest year's figure without a warning | These forms are understood. Any other number that is not understood stops the answer |
| 2 | High | Follow-ups that start with "And" dropped growth or change and returned the amount | Leading connectives are removed, and one reading per metric is required |
| 3 | Medium | Open questions about things a report never mentions still got an excerpt | The question is refused, and the reply names the missing word |
| 4 | Medium | "improving" did not match "improvement", so good passages were dropped | Word forms share a stem |
| 5 | Medium | Eight stored ledgers were older than the parser, and one row type was missed for Sirca FY2024 | Rebuilt. 28 rows were added, none changed. A test now compares ledgers with the parser |
| 6 | Medium | Natural wording such as "What does Berger say about dealers?" was refused | Routed to the search |
| 7 | Low | Amounts in billion were not supported | Added |
| 8 | Low | "Berger profit" gave an unhelpful hint | Asks whether you mean PBT or PAT |

### Found in the second round

| # | Severity | Problem | Fix |
|---|---|---|---|
| 9 | High | Questions with a false premise, such as "Why did the company acquire a cement plant?", got an unrelated excerpt | An answer check refuses them, 31 of 32 in the tests |
| 10 | Medium | Correct Gemini quotations were dropped when the PDF broke the line elsewhere | Spaces and line breaks may differ |
| 11 | Medium | Many open questions were refused because they held no word from a fixed list | Every open question is searched |
| 12 | Medium | The right passage often ranked fourth | Words close together count more |
| 13 | High | The Gemini key in use lies in an old backup | A copy without credentials was made. A new key is in use since 1 January 2027. The old one was deleted, and Google refuses it |

## Open points

- The private Space runs and passed its [live test](FINRAG_DEPLOYMENT_GUIDE.md#live-test) on 1 January 2027. Its memory use on Hugging Face was not measured.
- No qualified financial analyst has reviewed the answers.
- Commentary search is the weakest part. See the [accuracy audit](FINANCIAL_ACCURACY_AUDIT.md).
