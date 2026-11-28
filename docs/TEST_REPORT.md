# Test Report

Date: 2026-11-25 (Asia/Calcutta).

## Backend unit tests

Command (PowerShell):

```powershell
$env:PYTHONPATH='backend'
python -m unittest discover -v -s backend/tests -p 'test_*.py'
```

Result after changes: **28 tests passed** using `docker compose exec -T backend python -m unittest discover -s tests -q`. Coverage includes parser provenance, chunking, deterministic embeddings, RRF helper calculations and the RAG gate scale, prompt boundaries, evidence review rules, RBAC role permissions, mocked Redis session lifecycle and health checks, workspace-scope SQL construction, and development authentication fallback including expired-session rejection.

## Frontend checks

Ran the package scripts inside the rebuilt frontend container; both passed with exit code 0:

```powershell
npm run typecheck
npm run lint -- app lib
```

## Live local checks

- Docker Compose backend, PostgreSQL, Redis, Celery worker, and frontend started successfully.
- `GET /health` returned HTTP 200; `GET /ready` returned HTTP 200 with PostgreSQL and Redis healthy.
- Bootstrap and demo analyst login/logout returned success.
- Uploaded a temporary policy, reached `Ready`, retrieved one search result, and received one cited AI Analyst response in demo mode. The temporary document was deleted after the check.
- Parsed and uploaded both generated sample DOCX files. Both reached `Ready`; one Analyst comparison response cited both documents. Test uploads were deleted afterward.
- Frontend at `http://localhost:3001` returned HTTP 200 and runs Next.js 16.4.6.

## Not run

No end-to-end/browser run, AI retrieval benchmark, performance/load test, security scanner, or live Groq test was run. The full Acme sample workflow was not executed against the actual application.
