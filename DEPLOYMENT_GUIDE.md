# Free demo deployment (Vercel + Render + Supabase + Upstash + Cloudflare R2)

This guide is for a personal/portfolio demo. It uses free tiers only. The services can sleep or pause, have small quotas, and do not provide production uptime. Do not upload real or confidential contracts.

## Services and limits

- **Vercel Hobby:** hosts the Next.js frontend. Hobby is free for personal, non-commercial projects.
- **Render Free:** hosts the FastAPI backend. It sleeps after 15 minutes without requests, so its first request can be slow. This project uses synchronous document ingestion on the free plan because Render does not offer a free background worker.
- **Supabase Free:** PostgreSQL with pgvector; currently 500 MB database and 1 GB file storage (we use its database only). Projects with low activity may pause after a week.
- **Upstash Redis Free:** session store; currently 250 MB and 500,000 commands/month.
- **Cloudflare R2:** uploaded files; currently 10 GB-month Standard storage, 1 million Class A operations, 10 million Class B operations, and no egress charge within the free allowance.
- **Groq:** optional live AI. Keep the account on its free tier; rate limits apply. Without a key, the app uses its demo response and is not live AI.

Free quotas and terms can change. Do not choose a paid plan, enable pay-as-you-go, or add a billing method if you require a hard $0 bill. If a provider asks you to enable paid billing before creating a resource, stop and do not confirm it. When a free quota is reached, the service may pause, throttle, or reject requests.

## 1. Make sure GitHub has the code you are deploying

Repository URL: <https://github.com/YASHIKAA25/DocuSentinel>

The local project must be pushed to that repository before Vercel and Render can import it. This checkout has no GitHub remote or commit yet, so it is not currently connected to the URL above. A read-only check found no remote branches at that URL, so it appears empty. The frontend source is now included as normal files, and its old nested Git metadata is kept locally as an ignored backup.

In PowerShell, first check that local secret files are not staged:

```powershell
cd C:\Users\yashi\OneDrive\Desktop\docusentinel
git status --short
```

`.env`, `frontend/.env.local`, and `storage/` must not be included. Never paste keys/passwords into GitHub. The root `.gitignore` excludes these files. Do not use `git push --force`.

The current project files are staged locally. If the status confirms the secret files are absent, connect and push with:

```powershell
git branch -M main
git remote add origin https://github.com/YASHIKAA25/DocuSentinel.git
git status --short
git commit -m "Prepare DocuSentinel free demo deployment"
git push -u origin main
```

GitHub may ask you to sign in in a browser. If `git remote add` says `origin` already exists, stop and inspect `git remote -v`; don't replace it blindly. If the push says the remote is not empty or has unrelated history, stop and ask for help; never force-push.

## 2. Create the Supabase database

1. Sign up at <https://supabase.com> and create a Free project. Choose a database password and save it privately. Choose Singapore (or the closest available region).
2. In the project dashboard, open **SQL Editor**, run `CREATE EXTENSION IF NOT EXISTS vector;` and confirm there is no error.
3. Open **Project Settings → Database → Connection string** and choose **Session pooler**. Copy the URI. Do not post it in chat or GitHub.
4. For Render's `DATABASE_URL`, change only the URI prefix from `postgresql://` to `postgresql+psycopg2://`. Keep the host, port, database, username, and URL-encoded password intact. Use the session pooler URL, not a direct IPv6-only connection.

## 3. Create the Upstash Redis database

1. Sign up at <https://console.upstash.com> and create a **Redis** database on the Free plan, near Singapore.
2. From the database's **Details** page, copy its Redis URL (the TLS URL starts with `rediss://`). This is Render's `REDIS_URL`.
3. Keep this URL private. Do not select Pay as You Go.

## 4. Create the Cloudflare R2 bucket and key

1. Sign up at <https://dash.cloudflare.com> and open **R2 Object Storage**.
2. Create a **Standard** bucket, for example `docusentinel-files`, in a nearby location. Do not enable Infrequent Access or a paid add-on.
3. In **R2 → Manage R2 API Tokens**, create a token with **Object Read & Write** permission limited to this bucket. Save the Access Key ID and Secret Access Key when shown; the secret may only be displayed once.
4. Copy the Cloudflare account ID from the dashboard. Set the endpoint to `https://<ACCOUNT_ID>.r2.cloudflarestorage.com` (replace the placeholder). Set `S3_BUCKET` to the exact bucket name and `S3_REGION` to `auto`.
5. Never make this bucket public. The app accesses it through the API credentials.

## 5. Create the free backend on Render

1. Create a Groq API key at <https://console.groq.com/keys> if you want live AI. Stay on the Free tier; otherwise leave the key blank and use demo responses.
2. Open <https://dashboard.render.com/> → **New + → Blueprint** and connect `YASHIKAA25/DocuSentinel`, branch `main`.
3. Render should read `render.yaml` and show only one service, `docusentinel-api`, with the **Free** plan. Do not continue if it shows a paid worker/database/Redis service or any price.
4. When prompted, fill these values:

   - `DATABASE_URL`: the Supabase Session pooler URI with the prefix changed as described above.
   - `REDIS_URL`: the Upstash `rediss://...` URL.
   - `S3_ENDPOINT_URL`: your Cloudflare R2 account endpoint.
   - `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_BUCKET`: values from the R2 step.
   - `GROQ_API_KEY`: your free-tier key, or leave blank if the form permits it.
   - `BOOTSTRAP_ADMIN_EMAIL`: your email address.
   - `BOOTSTRAP_ADMIN_PASSWORD`: a unique long password. Store it in a password manager; it is used for the first admin account only.
   - `CORS_ORIGINS`: temporary value `http://localhost:3000`; update it after Vercel gives you the real URL.

   Render generates `SECRET_KEY` and sets `INGESTION_MODE=inline` from `render.yaml`.
5. Create the service and wait for the first deploy. Copy its URL, such as `https://docusentinel-api.onrender.com`.
6. Open `<backend-url>/health` and confirm JSON with `"status":"ok"`. Then open `<backend-url>/ready`; `postgres` and `redis` should both be `true`. If startup fails, open Render **Logs** and check the database/Redis/R2 environment variables. Do not share their values in screenshots.

## 6. Deploy the frontend to Vercel

1. Open <https://vercel.com/new> and import `YASHIKAA25/DocuSentinel` from GitHub. Use the free **Hobby** plan for a personal, non-commercial demo.
2. In project setup, set **Root Directory** to `frontend`.
3. Add environment variable `NEXT_PUBLIC_API_BASE_URL` = the Render backend URL, without a trailing slash, for example `https://docusentinel-api.onrender.com`.
4. Deploy and copy the frontend URL, such as `https://docusentinel.vercel.app`.

## 7. Connect CORS and verify the full app

1. In Render → `docusentinel-api` → **Environment**, change `CORS_ORIGINS` to the exact Vercel URL, including `https://` and without a trailing slash. Save; Render redeploys.
2. Open the Vercel URL, sign in with the bootstrap admin email/password, and start with one small fictional `.txt` or `.docx` file.
3. Wait for its status to become **Ready**. Inline ingestion means the upload may take time. Then open AI Analyst and ask a question answered by that document; check the citations.
4. If the frontend says **Failed to fetch**, check Render `/health`, then `/ready`, and confirm CORS matches the exact Vercel URL. If login fails, check the backend logs and confirm the admin bootstrap was created successfully.
5. Render sleeps after idle time; the first visit after that can take about a minute. Supabase may need to be resumed if its dashboard says the project is paused. Uploaded files are in R2 and are not stored on Render's temporary disk.

## What this free deployment is and is not

It produces one public Vercel link backed by the API, database, session store, document storage, and optional live Groq AI. It is a portfolio/demo deployment, not an always-on commercial product: the free services can sleep, pause, throttle, or change their quotas. Upload processing runs inside the API request without a background queue on this plan, so start with small files. Keep the project on free plans and monitor each provider's usage page.
