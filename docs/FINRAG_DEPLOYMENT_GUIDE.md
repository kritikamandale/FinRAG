# Deploy FinRAG on Render, Railway or Hugging Face Spaces

One container serves the page and the API. It needs no database, disk volume or second service. Nothing in this guide has been run against a real account yet. The container was tested on Linux with a 512 MB memory limit.

| | Hugging Face Spaces | Railway |
|---|---|---|
| Cost | PRO subscription, because Docker Spaces on the free CPU hardware require it | $0 on the Free plan, with no card. It includes $5 of usage a month and stops, without charging, if that runs out |
| Memory included | 16 GB | 0.5 GB on Free, which fits the default settings. Do not use `--reranker` there |
| Sleeps when idle | Yes, after about two days | On Free, after 5 to 10 minutes without outbound traffic. The next visit wakes it, and users sign in again |
| Upload | One command from this computer | Through a private GitHub repository |

Prices and limits change. Check [Hugging Face pricing](https://huggingface.co/pricing) and [Railway's Free plan](https://docs.railway.com/pricing/free-plan) first.

**For a deployment with no payment and no trial, use [Render's free web service](https://render.com/docs/free).** It has 512 MB of memory and a tenth of a CPU, so the first question after a pause takes several seconds. It sleeps after 15 idle minutes, wakes in about a minute, and users then sign in again. Its monthly limits are 750 running hours and 5 GB of traffic. Without a payment method on the account, Render suspends the service until the next month instead of charging. Citations open the company's own copy of the PDF there, to save traffic.

## 1. Build the folder

Run this from the repository root, on the computer that holds the prepared data.

```powershell
python -m scripts.bundle
```

It writes `dist/finrag`, about 93 MB. The script refuses to include `.env` or account files.

| Option | Effect |
|---|---|
| none | A clicked citation is downloaded from the company's official link, checked against the pinned SHA-256 and shown. If that site is slow or down, the browser is sent to the official link instead. |
| `--pdfs` | Adds smaller copies of all 35 reports, about 286 MB more. Citations then never depend on the companies' sites. The image exceeds 512 MB unpacked. |
| `--reranker` | Adds the 24 MB neural reranker for `FINRAG_RANKING=neural`. Allow 1 GB of memory. |

## 2. Prepare the sign-in secret

Create an account if you have none, then export it.

```powershell
python -m finrag.access yourname
```

```powershell
python -m finrag.access --export
```

The first command shows the login key once. The second prints one line with SHA-256 digests only. That line is the value of `FINRAG_ACCOUNTS`. Store it as a secret all the same.

## 3. Settings

| Name | Required | Value |
|---|---|---|
| `FINRAG_ACCOUNTS` | Yes, as a secret | The exported line. Without it nobody can sign in. |
| `GEMINI_API_KEY` | No, as a secret | Turns on Cloud mode. Every user then spends your Gemini quota. |
| `GEMINI_MODEL` | With the key | For example `gemini-3.1-flash-lite` |
| `FINRAG_ALLOWED_HOSTS` | Only for a custom domain on Railway | Exact hostnames, separated by commas |

The container sets everything else, including secure cookies. The hostnames that Hugging Face and Railway assign are accepted automatically.

## 4A. Hugging Face Spaces

1. Sign in from a terminal with a token that can write.

```powershell
hf auth login
```

2. Create the Space. `--protected` keeps the files private while the app is reachable.

```powershell
hf repos create YOUR_NAME/finrag --type space --sdk docker --protected
```

3. Open the Space's Settings, then Variables and secrets. Add `FINRAG_ACCOUNTS` as a secret.
4. Upload the folder.

```powershell
hf upload YOUR_NAME/finrag dist/finrag . --type space
```

5. Wait for the status Running, then open `https://YOUR_NAME-finrag.hf.space`.

Inside the huggingface.co page, sign-in and answers work too, but citations open the company's own copy of the PDF. Browsers do not share the embedded session with a new tab.

## 4B. Railway

The command `railway up` is unreliable at this size: [users report](https://station.railway.com/questions/railway-up-fails-with-500-on-90mb-uploa-532e61e8) failures at around 90 MB. Use a private GitHub repository that holds only the generated folder. Every file is under GitHub's 100 MB limit.

1. Create an empty private repository, for example `finrag-deploy`.
2. Publish the folder to it. Run these inside `dist/finrag`.

```powershell
git init -b main
```

```powershell
git add -A
```

```powershell
git commit -m "FinRAG deployment"
```

```powershell
git remote add origin https://github.com/YOUR_NAME/finrag-deploy.git
```

```powershell
git push -u origin main
```

3. In Railway choose New Project, then Deploy from GitHub repo. Railway finds the Dockerfile.
4. Under Variables add `FINRAG_ACCOUNTS`.
5. Under Settings set the healthcheck path to `/health`, keep one replica, and choose Generate Domain.

A new Railway account starts on a 30-day trial. When it ends, choose the Free plan on the Plans page and redeploy.

Do not enable Git LFS in that repository. A build can then receive small pointer files instead of the data.

## 4C. Render

1. Publish the folder to a private GitHub repository, as in steps 1 and 2 for Railway.
2. In the [Render dashboard](https://dashboard.render.com) choose New, then Web Service, and connect that repository.
3. Choose the Docker runtime and the Free compute plan.
4. Add the environment variable `FINRAG_ACCOUNTS`, set the health check path to `/health` and deploy.

Do not add a payment method if you never want to be charged.

## 5. Check the deployment

1. `/health` returns `{"status":"ok"}`.
2. Sign in. The library lists 35 reports.
3. Ask for the revenue of Asian Paints in FY2026. The answer is 35,583.54 INR crore, page 260.
4. Open that citation.

## Update or roll back

Rebuild the folder and upload it again. Rebuilding replaces `dist/finrag`, including a `.git` folder inside it, so for Railway copy the new files into a clone of `finrag-deploy`. To roll back, redeploy the previous commit on either host.

## Limits to know

- Keep one replica and one worker. Sessions and rate limits live in memory, so a restart or a sleeping Space signs everyone out.
- Container disks are temporary. The app stores nothing it needs to keep.
- To remove a user, delete that user's pair from `FINRAG_ACCOUNTS`. The host restarts the app and the login stops working.

## Run the same image locally

This needs Docker. Put the exported line in `.env` as `FINRAG_ACCOUNTS`, then open http://127.0.0.1:7860.

```powershell
docker compose up --build
```
