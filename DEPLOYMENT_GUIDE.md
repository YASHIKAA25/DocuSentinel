# Publish DocuSentinel with Vercel, Render, and Cloudflare R2

This guide creates one public frontend URL while keeping the FastAPI API, Celery worker, PostgreSQL, Redis-compatible queue, and uploaded files on services that persist data. It is aimed at a personal demo, not confidential customer data or a production compliance product.

## What you need

- A GitHub account and a **private** repository for this project.
- A Render account for the API, background worker, PostgreSQL, and Key Value (Redis-compatible).
- A Vercel account for the Next.js frontend.
- A Cloudflare account and a private R2 bucket for uploaded documents. The API and Celery worker are separate Render services, so local container disk is not shared between them.
- A Groq API key if you want live model-generated responses. Without it, the app can run with its deterministic demo response, but this is not live Groq AI.

Before creating Render services, create the private R2 bucket and an access token scoped to that bucket. Keep the token ID, token secret, bucket name, and account ID endpoint ready for the Render environment form; never add them to GitHub.

## 1. Put only safe project files on GitHub

The root `.gitignore` excludes `.env`, `frontend/.env.local`, local uploads, Python caches, and build output. Never upload or paste secret values into GitHub. Keep `.env.example` as the placeholder template.

In Ubuntu WSL, from the project directory:

```bash
cd /mnt/c/Users/yashi/OneDrive/Desktop/docusentinel
git init
git add .
git status --short
```

Before continuing, confirm that `.env`, `frontend/.env.local`, and `storage/` do **not** appear in the staged file list. Create an empty private repository on GitHub, then connect and push it:

```bash
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_NAME/YOUR_PRIVATE_REPO.git
git commit -m "Prepare DocuSentinel deployment"
git push -u origin main
```

Replace the two uppercase placeholders with your GitHub account and repository. Do not publish this app as a public repository while you are learning deployment; the repository contains application code and sample documents.

## 2. Create Render services from the Blueprint

1. Open [Render Dashboard](https://dashboard.render.com/), choose **New → Blueprint**, and connect the private GitHub repository.
2. Render reads `render.yaml` and previews the services it will create: API, Celery worker, PostgreSQL, and Key Value. Choose the Singapore region for these services.
3. Confirm the resource list and create the Blueprint. The API has a public HTTPS URL; the worker, database, and Redis-compatible queue are internal services.
4. Enter the prompted secrets in the API service’s **Environment**: `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD`, `GROQ_API_KEY`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, and `S3_BUCKET`. Use a new, unique, long admin password. Leave no placeholder passwords in production. The endpoint is `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`; `S3_REGION` is already `auto`.
5. Save the environment variables and let the API redeploy. The worker reads the same R2 values from the API service through Render's internal service references.
6. Open the API service URL with `/health` and `/ready`. `/ready` should return `"status":"ready"` with both PostgreSQL and Redis checks true.

The bootstrap admin is created once on production startup from the two configured `BOOTSTRAP_ADMIN_*` values. The API does not seed the local demo accounts outside development.

## 3. Deploy the frontend to Vercel

1. Open [Vercel](https://vercel.com/new) and import the same GitHub repository.
2. Set **Root Directory** to `frontend`; keep the Next.js framework preset and default build/install commands.
3. Add the environment variable `NEXT_PUBLIC_API_BASE_URL` with the public Render API URL, for example `https://docusentinel-api.onrender.com` (use the actual URL shown by Render).
4. Deploy. Vercel gives the frontend a public `https://….vercel.app` URL.

## 4. Allow the Vercel URL in backend CORS

1. Copy the exact production Vercel URL, including `https://` and no trailing slash.
2. In Render → `docusentinel-api` → **Environment**, add `CORS_ORIGINS` with that exact URL. For example: `https://your-project.vercel.app`.
3. Save the change and let Render redeploy the API.
4. If you later add a custom domain or change the Vercel URL, update `CORS_ORIGINS` and redeploy the API.

## 5. Test the public deployment

1. Open the Vercel URL and sign in with the bootstrap admin email and password you set in Render.
2. Upload one of the fictional DOCX files in `sample_documents/`; select **Contract** for the agreement and **Policy** for the policy.
3. Wait for the upload status to become **Ready**. This checks the API, database, R2 file transfer, Redis queue, and worker together.
4. Ask AI Analyst: “Compare the security incident reporting deadlines in these two documents.” Check that the response has citations for the uploaded documents.
5. If upload fails, check Render API and worker logs, verify the R2 bucket settings, then check `CORS_ORIGINS` and `NEXT_PUBLIC_API_BASE_URL` for exact URL spelling.

## Cost and demo limitations

For always-on small Render services, current listed baseline prices are about $7/month for the API, $7/month for the worker, $6/month for small PostgreSQL, and $10/month for 256 MB Key Value: about **$30/month**, plus any storage, bandwidth, tax, and Groq usage. Vercel Hobby is free only for personal/non-commercial use. Cloudflare R2 currently includes 10 GB-month of Standard storage and free egress within its free tier. Prices and plan limits can change; check provider billing pages before creating resources.

Render free web services spin down after 15 minutes idle; free PostgreSQL expires after 30 days; free Key Value does not persist data; and background workers/persistent disks are paid. Those free limits make a fragile demo for this app. See [Render free-plan limits](https://render.com/docs/free), [Render pricing](https://render.com/pricing), [Vercel Hobby terms](https://vercel.com/docs/plans/hobby), and [Cloudflare R2 pricing](https://developers.cloudflare.com/r2/pricing/).

## Product boundary

This deployment is suitable for a portfolio/demo using fictional or non-sensitive files. The project still uses deterministic token-hash embeddings and has no malware-scanning pipeline or formal migration rollout. Do not upload confidential customer contracts or represent its findings as a compliance certification. Production customer use needs a security review, stronger password hashing/session design, backup/restore drills, migration management, upload scanning, access-control tests, and model/retrieval evaluation.
