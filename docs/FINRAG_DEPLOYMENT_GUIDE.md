# Deploy FinRAG on Hugging Face

Hugging Face is the only hosting platform for FinRAG. It costs nothing. **The Space `Critika/finrag` has been running since 1 January 2027** and is public. Its address is https://critika-finrag.hf.space.

## The web page

Visitors open the address, type a question or choose a company, a measure and a year, and get the answer with links to the cited pages. They need no key and no account.

| Protection | Value |
|---|---|
| Gemini | Never used for visitors, so they cannot spend your quota |
| Limits | 20 questions a minute per visitor, 120 for all visitors together, 4 at the same time |
| Everything else | The API endpoints still need a FinRAG key |
| Page security | Only the page's own script runs, and answers are shown as plain text |
| History | Up to 20 conversations in the page's memory. Nothing is stored in the browser or on the server, and a refresh deletes them |

To switch the page off, set the variable `FINRAG_PAGE` to `0` in the settings of the Space.

## Why a Gradio Space on ZeroGPU

| Option on a free account | Possible? |
|---|---|
| Docker or Gradio on CPU Basic | No. [Both need a paid plan](https://huggingface.co/docs/hub/spaces-overview) |
| **Gradio on ZeroGPU** | **Yes, up to two Spaces**, for accounts [older than 30 days with a verified email](https://huggingface.co/docs/hub/spaces-zerogpu) |
| Static Space | Free, but it cannot run Python on a server |
| Community grant | Must be requested and approved, so it is no basis for a plan |

`space/app.py` starts the normal FastAPI app and mounts Gradio beside it. FinRAG needs no GPU, so it never requests one and uses none of the daily GPU quota. Older versions of the `spaces` package refused to start without a GPU function. Version 0.52 and later do not. Hugging Face's builder installs its own exact version (0.52.1 on 1 January 2027), so `space/requirements.txt` only sets a range.

Hugging Face does not say whether it welcomes CPU-only apps on ZeroGPU. It could change its free offer.

## Deploy

1. Create a token with write access at https://huggingface.co/settings/tokens. After the first deployment, replace it with a fine-grained token that can write to this Space only.
2. Sign in. Paste the token when asked. It is not shown.

```powershell
.\.venv\Scripts\Activate.ps1
hf auth login
```

3. Build the folder.

```powershell
python -m scripts.bundle
```

4. Deploy. Give the visibility that the Space has now.

```powershell
python -m scripts.deploy_space --visibility public
```

| Visibility | Effect |
|---|---|
| `public` | Any program with a FinRAG key can call the API. Everyone can read the uploaded code and report data |
| `private` | Only you can read it. Callers also need a Hugging Face token of an account with access |

Add `--gemini` to store the Gemini key from `.env` as a secret. Every user then spends your quota. Run the command without it to leave the stored key unchanged.

The script creates the Space on the free `zero-a10g` hardware, stores the secrets, uploads the files and follows the build. It stops if the Space reports any other hardware. Paid hardware also needs a payment method and prepaid credits, so do not add them.

5. Test the live API. Put your FinRAG login key into a text file outside this folder.

```powershell
python -m scripts.deploy_space --check C:\path\key.txt --restart
```

This checks health, readiness, sign-in, the web page, a figure with its page, a follow-up, a quotation with its page, a false premise and an unsupported year. It then restarts the Space and checks again.

## Live test

Measured on 1 January 2027 against the running Space.

| Test | Result |
|---|---|
| Live check with 11 requirements | 11 of 11, before and after a restart |
| Figures, a random sample of 140 questions, 20 of them unsupported | 140 of 140 correct, with the right page or a refusal |
| Commentary, the 24 questions of the last set | Same pages as the local run in all 24 |
| Gemini, 5 questions | 4 quotations from the expected page, 1 refusal although the report has an answer |
| While private: requests without a Hugging Face token | 404, even with a FinRAG key |
| Since public: the 11 requirements without a Hugging Face token | 11 of 11 |
| Web page in a browser, six live questions and the view inside huggingface.co | Worked, without script errors |
| Pick lists, all 728 possible questions, run locally | 726 answered from the right reports. The other two have no matching figure |
| Visitor limit | Stops after 20 questions a minute, also with invented addresses |
| Answer time seen by the client | Median 0.9 s. One request took 16 s on the network |
| Time on the server | Median 0.02 s for figures and local commentary together |

The temporary test login was removed afterwards, and its key is refused.

## Settings of the Space

| Name | Kind | Purpose |
|---|---|---|
| `FINRAG_ACCOUNTS` | Secret | Accounts as digests. Set by the script |
| `GEMINI_API_KEY` | Secret | Optional |
| `GEMINI_MODEL` | Variable | Needed with the key, for example `gemini-3.1-flash-lite` |
| `FINRAG_CORS_ORIGINS` | Variable | Web apps on other sites that may call the API |
| `FINRAG_RANKING` | Variable | `baseline` by default |
| `FINRAG_PAGE` | Variable | `0` switches the web page off. It is on by default in the Space |
| `FINRAG_DOCS` | Variable | `0` hides `/docs` |

Hugging Face sets `SPACE_HOST` itself, and FinRAG accepts only that hostname.

## Behaviour

- The Space [goes to sleep](https://huggingface.co/docs/hub/spaces-gpus) after 48 hours without use. The next request wakes them and has to wait for the start.
- The disk is temporary. Everything the engine needs is uploaded with it, so a restart loses only sessions and rate limits.
- To update, run steps 3 and 4 again. To go back, use the commit history of the Space.
- To add a user, run `python -m finrag.access username` in a terminal and deploy again. The key is shown once.
- To remove a user, delete the file in `data/accounts` and deploy again.

## If something fails

| Message | Meaning |
|---|---|
| Hugging Face refused to create the Space (402 or 403) | The account is not eligible, or already has two ZeroGPU Spaces. Nothing was charged |
| BUILD_ERROR | The script prints the end of the build log. Usually a package version. Keep pydantic at 2.12 or older |
| Conflict about `spaces` in the build log | Hugging Face installs its own exact version. Widen the range in `space/requirements.txt` |
| No @spaces.GPU function detected | An older `spaces` package was installed. Check `space/requirements.txt` |
| 400 Invalid host header | The address is not in `SPACE_HOST`. Add it to `FINRAG_ALLOWED_HOSTS` |

## Run the Space locally

```powershell
$env:PYTHONPATH = "."; python space/app.py
```

Then open http://127.0.0.1:7860/docs.
