# Backend audit and remediation

31 December 2026, branch `slim-deploy`. This report covers the backend: the Phase 5 defects, the API, security and measurements. See also the [project audit](FINAL_PROJECT_AUDIT.md) and the [financial accuracy audit](FINANCIAL_ACCURACY_AUDIT.md).

## Status

| Area | Result |
|---|---|
| Phase 5G, 5I and final 5K defects | Resolved in this code |
| Automated tests | 268 passed on Windows on 1 January 2027. One more runs only on Linux and last passed on 31 December |
| Financial figures against the PDFs | 2,778 of 2,778 equal |
| Hosting | One public Hugging Face Space, Gradio on the free ZeroGPU tier |
| Commentary | 119 of 130 strict cases locally, 118 with live Gemini |
| Live deployment | Running since 1 January 2027. See the [live test](FINRAG_DEPLOYMENT_GUIDE.md#live-test) |
| Analyst review | **Not done** |

## Phase 5 defects

The Phase 5F to 5K work existed only as local candidates. None had been merged, and the reports of 5G, 5I and 5K all ended in "failed, hold for review". The candidates patched individual phrases, and each new round found other wordings that failed.

The committed code did not have those candidates. It had a stop-gap that calculated growth for revenue only and refused it for every other figure. That avoided most wrong numbers, but EBITDA growth, changes in crore and many follow-ups were not available, and some wordings still returned a plain amount.

All questions below start from Asian Paints. "Before" is the last committed code (1c36819), run again on 31 December.

| Source | Question | Phase 5 candidate | Before | Now |
|---|---|---|---|---|
| 5G | What was the percentage movement in EBITDA FY2025 | EBITDA amount, 6,356.43 crore | Refused | −24.3817 %, page 223 |
| 5I, I1 | How many crore did EBITDA change in FY2025? | EBITDA amount | Refused | −2,049.51 INR crore, page 223 |
| 5I, I2 | Compare revenue and EBITDA FY2025. Then: What about percentage movement? | Growth for revenue, amount for EBITDA | Refused | −4.4770 % and −24.3817 % |
| 5I, I3 | EBITDA percentage movement FY2025. Then: What about FY2026? | Refused | Refused | 16.8533 %, page 233 |
| 5I, I3 | The same start. Then: add Berger | Refused | Refused | Asian Paints −24.3817 %, Berger 1.0127 % |
| 5I, I4 | What percentage movement did EBITDA record during FY2025? | Refused | Refused | −24.3817 % |
| 5K, H1 | disclosed EBITDA FY2025 | Text passage | Text passage | Issuer-reported EBITDA, 6,578.82 INR crore |
| 5K, H2 | FY2025 EBITDA not percentage in lakh | Amount in crore | Refused | 635,643 INR lakh |
| 5K, H3 | FY2025 EBITDA not in rupees | Amount in crore | Refused | Asks for a unit |
| 5K, H4 | EBITDA growth FY2025/27 | Invalid span accepted | Refused | Refused, span not recognised |
| 5K, M1 | FY2025 EBITDA higher | **EBITDA amount** | **EBITDA amount** | Asks: percentage or absolute change |
| 5K, M2 | FY2025 EBITDA ÷ revenue | Symbol ignored | **Two amounts, symbol ignored** | Refused, ratios between metrics are not inferred |

The candidate column is taken from the phase reports. For 5K the wording is shortened to the pattern each finding describes.

## What changed

**Financial meaning.** `finrag/operations.py` gives each metric one operation: level, percentage growth, absolute change or percentage points. An unknown word or number stops the figure route and is named in the reply. Follow-ups use the same grammar.

**Retrieval.** Vectors are searched with FAISS, with NumPy as a fallback that returns the same results. Words match in all their forms. A question is refused when the report never mentions its subject, or when no passage answers it. The small ONNX model makes that last check. It does not rank.

**API.** Version 4.0 has `POST /api/query` for plain JSON, API keys in a header, documentation at `/docs`, `/ready`, and an optional list of allowed web origins. The streaming route `/api/ask` works as before.

**Hosting.** `space/app.py` starts the API as a Gradio Space. `scripts/deploy_space.py` creates, updates and tests it, and stops if the hardware is not free. All other hosting files and services were removed.

**Reliability.** Gemini calls stop after three attempts or 30 seconds, and are not repeated after a quota or key error. A damaged evidence file leads to a refusal instead of a server error.

## The Space, tested on Linux

The packages were installed with the command that Hugging Face Spaces are reported to use, on Python 3.12. The app ran with ZeroGPU switched on, against a stand-in for its device service.

- The Space reported its start and requested no GPU.
- Health, readiness, documentation, sign-in, a figure, its page and a follow-up worked over HTTP.
- Gradio's own routes returned 401 without a key.
- Pydantic had to move from 2.14 to 2.12.5, because `gradio[mcp]` allows nothing newer.

Total size is 576 MB and peak memory was 440 MB. See [sizes and speed](STORAGE_AND_RECOVERY.md).

## Security

| Check | Result |
|---|---|
| Known vulnerabilities in the installed packages | One, in Pillow 13.0.0. See below |
| Code scan with bandit | Four medium notes: three downloads or calls to fixed https addresses, and listening on all interfaces, which a Space needs |
| Secrets in tracked, new or uploaded files | None found, also not in the Git history. The bundle script refuses `.env` and account files |
| Secrets in old backups | A Gemini key was in `snapshot.zip`. The key is replaced and the archive deleted. See the [cleanup report](CLEANUP_AND_STORAGE_REPORT.md) |
| Sign-in | Every question needs a key. Keys are stored as digests. Wrong keys are limited to 60 a minute without blocking valid ones |
| Uploads | The API has none |
| Request limits | 16 KB, 900 characters, 180 requests a minute, six answers at once |
| Logs | No questions, answers, names or keys |
| Debug mode | Off. Errors give no internal details |
| Hugging Face token | Not available yet, so its permissions could not be checked |

### Pillow

[CVE-2026-137940](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) lets a crafted image crash a program that uses Pillow's `ImageMath` to divide by −1. It exposes no data.

- **No fixed release exists yet.** All versions up to 13.0.0 are affected, so moving to another version does not help. The fix is planned for 13.1.0, due on 2 January 2027.
- **FinRAG cannot trigger it.** Neither FinRAG nor Gradio nor the other installed packages use `ImageMath`, and the API accepts no images.
- **The Space needs one new line.** Hugging Face reuses installed packages while `space/requirements.txt` is unchanged, so a plain rebuild can keep the old version. After the release, add `pillow>=13.1.0,<14` there, build and deploy, and check the version in the build log. Gradio allows every version below 14. For development, change the line in `requirements.lock`.

### Replace the Gemini key

A new key has been in `.env` and in the Space since 1 January 2027. It is not in any backup. The old key was deleted the same day, and Google refuses it. The archive that held it, `snapshot.zip`, is deleted too.

The steps need your Google login.

1. Create a new key at https://aistudio.google.com/apikey.
2. Put it into `.env` as `GEMINI_API_KEY`. Check it with `python -m finrag "Why did raw material costs change?" --reports berger-2026 --gemini`.
3. Delete the old key on the same page.

Tests also cover parallel requests, timeouts, retries, invalid input and damaged files.

## Corpus: all 35 reports kept

Using only the 21 reports of FY2024 to FY2026 would save 20 MB. It would lose 19 of the 100 regression answers and 65 of 70 five-year trends.

## Open points

1. Sign in to Hugging Face, deploy, and run the live check in the [deployment guide](FINRAG_DEPLOYMENT_GUIDE.md).
2. Have a financial analyst review a sample of answers before anyone relies on them.
3. Replace the Gemini key, then rebuild after Pillow 13.1.0 is released.
4. Commentary is weaker than figures. See the misses in the [accuracy audit](FINANCIAL_ACCURACY_AUDIT.md).
