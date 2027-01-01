# Deploy FinRAG on Hugging Face

Hugging Face is the only hosting platform for FinRAG. It costs nothing. **The Space has not been created yet, because that needs your sign-in.** The same files were run on Linux with a stand-in for the ZeroGPU service, and the live check passed against a local copy, before and after a restart.

## Why a Gradio Space on ZeroGPU

| Option on a free account | Possible? |
|---|---|
| Docker or Gradio on CPU Basic | No. [Both need a paid plan](https://huggingface.co/docs/hub/spaces-overview) |
| **Gradio on ZeroGPU** | **Yes, up to two Spaces**, for accounts [older than 30 days with a verified email](https://huggingface.co/docs/hub/spaces-zerogpu) |
| Static Space | Free, but it cannot run Python on a server |
| Community grant | Must be requested and approved, so it is no basis for a plan |

`space/app.py` starts the normal FastAPI app and mounts Gradio beside it. FinRAG needs no GPU, so it never requests one and uses none of the daily GPU quota. Older versions of the `spaces` package refused to start without a GPU function. Version 0.53, which is required here, does not.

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

4. Deploy. The first Space is meant to be private.

```powershell
python -m scripts.deploy_space --visibility private
```

| Visibility | Effect |
|---|---|
| `public` | Any program with a FinRAG key can call the API. Everyone can read the uploaded code and report data |
| `private` | Only you can read it. Callers also need a Hugging Face token of an account with access |

Add `--gemini` to store the Gemini key from `.env` as a secret. Every user then spends your quota. **Replace the key first**, as described in the [security report](BACKEND_AUDIT_AND_REMEDIATION.md), because the current one is in an old backup.

The script creates the Space on the free `zero-a10g` hardware, stores the secrets, uploads the files and follows the build. It stops if the Space reports any other hardware. Paid hardware also needs a payment method and prepaid credits, so do not add them.

5. Test the live API. Put your FinRAG login key into a text file outside this folder.

```powershell
python -m scripts.deploy_space --check C:\path\key.txt --restart
```

This checks health, readiness, sign-in, a figure with its page, a follow-up, a quotation with its page, a false premise and an unsupported year. It then restarts the Space and checks again.

## Settings of the Space

| Name | Kind | Purpose |
|---|---|---|
| `FINRAG_ACCOUNTS` | Secret | Accounts as digests. Set by the script |
| `GEMINI_API_KEY` | Secret | Optional |
| `GEMINI_MODEL` | Variable | Needed with the key, for example `gemini-3.1-flash-lite` |
| `FINRAG_CORS_ORIGINS` | Variable | Web apps on other sites that may call the API |
| `FINRAG_RANKING` | Variable | `baseline` by default |
| `FINRAG_DOCS` | Variable | `0` hides `/docs` |

Hugging Face sets `SPACE_HOST` itself, and FinRAG accepts only that hostname.

## Behaviour

- Free Spaces [go to sleep](https://huggingface.co/docs/hub/spaces-gpus) when nobody uses them for a while. The next request wakes them and has to wait for the start.
- The disk is temporary. Everything the engine needs is uploaded with it, so a restart loses only sessions and rate limits.
- To update, run steps 3 and 4 again. To go back, use the commit history of the Space.
- To remove a user, delete the file in `data/accounts` and deploy again.

## If something fails

| Message | Meaning |
|---|---|
| Hugging Face refused to create the Space (402 or 403) | The account is not eligible, or already has two ZeroGPU Spaces. Nothing was charged |
| BUILD_ERROR | The script prints the end of the build log. Usually a package version. Keep pydantic at 2.12 or older |
| No @spaces.GPU function detected | An older `spaces` package was installed. Check `space/requirements.txt` |
| 400 Invalid host header | The address is not in `SPACE_HOST`. Add it to `FINRAG_ALLOWED_HOSTS` |

## Run the Space locally

```powershell
$env:PYTHONPATH = "."; python space/app.py
```

Then open http://127.0.0.1:7860/docs.
