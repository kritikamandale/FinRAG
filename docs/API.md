# FinRAG API

Interactive documentation is at `/docs`, and the OpenAPI description at `/openapi.json`. Generate a client from that file if you want one.

The address is `https://critika-finrag.hf.space`. Locally it is `http://127.0.0.1:8000`. People who only want to ask questions can use the web page at `/`.

## Sign in

| Client | How |
|---|---|
| Program, notebook or web app on another site | Send the login key as `X-API-Key: <key>` |
| Tools that only support bearer tokens | `Authorization: Bearer <key>` |
| Browser app on the same address | `POST /api/session` sets a cookie for eight hours. Send `X-Finrag: 1` with every POST and DELETE |

On a private Space send both headers: `Authorization: Bearer <Hugging Face token>` for Hugging Face and `X-API-Key` for FinRAG. Never put a key into the code of a public web page.

## Endpoints

| Method and path | Account | Purpose |
|---|---|---|
| `GET /health` | No | The process is running |
| `GET /ready` | No | 200 when all evidence and the model are in place, otherwise 503 |
| `GET /docs`, `GET /openapi.json` | No | Documentation |
| `GET /` | No | The web page, when `FINRAG_PAGE` is `1`. Otherwise it leads to `/docs` |
| `POST /api/guest` | No | Used by the web page only. No Gemini, 20 questions a minute per visitor and 120 together |
| `POST /api/query` | Yes | One question, one JSON answer |
| `POST /api/ask` | Yes | The same engine over server-sent events |
| `GET /api/reports` | Yes | The covered reports and their keys |
| `GET /api/reports/{key}/pdf` | Yes | The official PDF |
| `GET /api/benchmark` | Yes | Results of the regression evaluation |
| `POST`, `DELETE /api/session` | | Sign in and out with a cookie |

There is no upload endpoint. New reports are reviewed and added offline. On Hugging Face, Gradio's own routes under `/gradio` need the same key and offer no function.

## POST /api/query

| Field | Default | Meaning |
|---|---|---|
| `question` | required | Up to 900 characters |
| `reports` | the seven FY2026 reports | Keys such as `asian-2025`. Companies and years named in the question take precedence |
| `cloud` | `false` | Let Gemini pick the exact quotation. Needs a key on the server |
| `context` | none | The `context` of the previous answer, for a follow-up |

```python
import requests

url, headers = "https://YOUR-HOST/api/query", {"X-API-Key": "YOUR_KEY"}
first = requests.post(url, headers=headers, json={"question": "Asian Paints EBITDA growth FY2025"}, timeout=60).json()
print(first["figures"][0]["value"], first["figures"][0]["unit"])

then = requests.post(
    url, headers=headers, json={"question": "What about FY2026?", "context": first["context"]}, timeout=60
).json()
```

| Reply field | Meaning |
|---|---|
| `status` | `answered` or `abstained` |
| `kind` | `row` for figures, `passage` for excerpts, `mixed` for both, `none` |
| `answer` | The full text with page references. When abstaining, it says what to change |
| `figures` | Report, metric, exact decimal `value` as text, unit, basis, formula and cited lines |
| `citations` | Report, page, exact text and a link to that page in the official PDF |
| `read_as` | The question after a spelling correction, or null. Show it to the user |
| `suggestions` | After a refusal, up to three similar questions that have an answer. Let the user choose one |
| `missing` | Requested reports or measures without evidence |
| `context` | Send it back with a follow-up. `null` after an abstention, so keep the earlier one |

An abstention is a normal 200 reply. Check `status` before you use `figures`.

## Units

Amounts are in INR crore unless the question names lakh, million, billion or thousand. Percentage changes use `%`. Margin changes use `percentage points`. Keep `value` as a decimal in your program, not as a float.

## Fiscal years

FY2025, FY25, FY'25, FY2024-25, 2024-25, fiscal 2025 and "the year ended 31 March 2025" all mean the year that ends in March 2025. A number that is not understood stops the answer, so a figure never comes from the wrong year.

## POST /api/ask

The body is `report`, `compare`, `question`, `cloud` and `context`. The stream sends `status`, then one `answer` or `failure` event.

## Errors and limits

| Status | Meaning |
|---|---|
| 401 | Missing or wrong key |
| 403 | A cookie request without `X-Finrag: 1` |
| 404 | Unknown report |
| 411, 413 | No content length, or a body over 16 KB |
| 422 | Invalid fields, reports or context |
| 429 | A limit was reached. Wait for the seconds in `Retry-After` |
| 502 | Gemini could not finish. Retry, or set `cloud` to `false` |
| 503 | Six answers are already running. Retry shortly |

Each account may send 180 requests a minute, and 10 Gemini requests a minute up to 100 a day. Gemini timeouts and server errors are retried up to twice within 30 seconds. A Gemini rate limit is reported at once, so retries never use up the free quota.
