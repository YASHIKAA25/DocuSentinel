# Linux Local Setup

This setup was verified on the user's Windows machine through its Ubuntu WSL Docker Compose environment. Backend, PostgreSQL, Redis, worker, and frontend containers started; health/readiness and bootstrap login/logout were checked locally.

## Docker Compose (recommended)

From the project root:

```bash
cp .env.example .env
```

Edit `.env` locally. Use a unique long `SECRET_KEY` and bootstrap password. For offline demo behavior set `DEMO_MODE=true` and `LOCAL_MOCK=true`. For Groq, set `LOCAL_MOCK=false` and `GROQ_API_KEY` in this backend-only file. Do not paste the key into shell history or commit `.env`.

In development, **Use Admin Account** fills the local defaults `yashikaa2405@gmail.com` / `yashika`; if you set a custom `BOOTSTRAP_ADMIN_EMAIL` or `BOOTSTRAP_ADMIN_PASSWORD`, enter those configured values instead. **Use Demo Analyst** uses `elena.garcia@acme.example` / `demo`. Synthetic development account passwords are synchronized on API startup; this does not run outside development.

```bash
docker compose up --build -d db redis backend worker frontend
docker compose ps
curl -fsS http://localhost:8000/health
curl -i http://localhost:8000/ready
```

`/health` checks that the API process responds. `/ready` must report PostgreSQL and Redis as true; HTTP 503 means inspect `docker compose logs db redis backend`. Swagger UI is at <http://localhost:8000/docs>; the frontend is at <http://localhost:3001>.

The backend lifespan calls `initialize_database()` and seeds synthetic development data. There is no configured Alembic migration environment in the current repository; do not run `alembic upgrade` against real data. Compose named volume `postgres_data` persists DB contents. `docker compose down` stops services while preserving that volume. Do not use `-v` unless intentionally removing local database data.

## Python-only backend

Requires Python 3.11, PostgreSQL with pgvector, and Redis. In a virtual environment:

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Set `DATABASE_URL`, `REDIS_URL`, `STORAGE_ROOT`, and other settings in the root `.env`. Compose hostnames `db` and `redis` only resolve inside the Compose network; for host-run Python use `localhost` and Redis host port `6380` (Postgres `5432`). Initialize the local schema with:

```bash
PYTHONPATH=. python init_db.py
```

Start API and worker in separate shells:

```bash
PYTHONPATH=. uvicorn main:app --host 127.0.0.1 --port 8000
PYTHONPATH=. celery -A workers.celery_app worker --loglevel=info -Q ingestion,evaluation
```

If local Tesseract is installed, optional image OCR can run; full PDF page rendering OCR is not implemented. For API startup failures inspect database URL reachability and pgvector extension permissions. For worker failures inspect Redis broker connectivity and `docker compose logs worker` when using Compose.

## API smoke workflow

Register a local user, save the returned access token in a shell variable without printing it, then upload a file:

```bash
curl -sS -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"owner@example.test","password":"replace-with-a-local-password","full_name":"Demo Owner","organization_name":"Acme SaaS"}'
```

Use the returned `access_token` as a bearer token (or the session cookie) for subsequent requests:

```bash
curl -sS -X POST http://localhost:8000/api/v1/documents \
  -H "Authorization: Bearer $TOKEN" \
  -F 'file=@/path/to/sample.pdf' -F 'document_type=Policy'
curl -sS http://localhost:8000/api/v1/documents -H "Authorization: Bearer $TOKEN"
curl -sS -X POST http://localhost:8000/api/v1/search \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"query":"incident response notification period","top_k":5}'
curl -sS -X POST http://localhost:8000/api/v1/rag/ask \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"query":"What is the incident response notification period?","top_k":5}'
curl -sS http://localhost:8000/api/v1/reports/gaps -H "Authorization: Bearer $TOKEN"
```

Inspect citations for document/version/page or structural location. These commands were not run in this environment. A successful upload returns a `job_id` and status; inspect the document listing for processing state. `Ready` indicates technical processing completed, not that evidence is sufficient or correct.

## Automated checks and shutdown

```bash
cd backend
PYTHONPATH=. python -m unittest discover -v -s tests -p 'test_*.py'
cd ..
docker compose down
```

Tests use unittest. `docker compose down` stops containers and preserves persistent data. Do not add `-v` unless explicitly deleting the DB volume.
