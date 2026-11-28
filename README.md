# DocuSentinel

DocuSentinel is a local-first document intelligence prototype for organizing business documents, finding source passages, asking evidence-grounded questions, and reviewing document-to-control evidence mappings. It supports compliance preparation; it does **not** certify or guarantee compliance.

## Current stack

- FastAPI modular monolith (`backend/`) with SQLAlchemy models.
- PostgreSQL with pgvector extension and Redis sessions/broker.
- Celery ingestion worker and local filesystem storage adapter.
- Deterministic hashed-token embeddings and Python-side keyword/vector rank fusion for the current demo. Groq-compatible generation is optional.
- Next.js frontend (`frontend/`).

See [architecture](docs/ARCHITECTURE.md), [known limitations](docs/KNOWN_LIMITATIONS.md), and [implementation status](docs/IMPLEMENTATION_STATUS.md) for verified scope and risks.

## Start locally with Docker Compose

Copy `.env.example` to `.env` and edit local secrets before starting. For offline demo behavior, set demo/local mock appropriately. For live Groq answers, disable local mock and set `GROQ_API_KEY` in the root `.env`; never put it in the frontend environment.

```bash
docker compose up --build
```

- Frontend: <http://localhost:3001>
- Swagger UI: <http://localhost:8000/docs>
- Liveness: <http://localhost:8000/health>
- Readiness: <http://localhost:8000/ready>

The Compose database volume is persistent. `docker compose down` preserves data; do not add `-v` unless deleting the local DB is intended. The API initializes schema on startup using `create_all` and additive SQL; Alembic is not configured as a migration workflow.

See [Linux setup](docs/LINUX_SETUP.md) for Python-only setup, registration, upload, search, and RAG curl examples.

For a ready-to-upload test pair, see [sample test documents](sample_documents/README.md): a fictional vendor agreement and a third-party security policy with deliberate differences for citation and comparison questions.

For a free-tier personal demo deployment, follow the [Vercel + Render + Supabase + Upstash + Cloudflare R2 guide](DEPLOYMENT_GUIDE.md). The Render Blueprint is in `render.yaml` and creates only the free API service; the external providers are configured by following the guide.

## Backend unit tests

PowerShell:

```powershell
$env:PYTHONPATH='backend'
python -m unittest discover -v -s backend/tests -p 'test_*.py'
```

Linux:

```bash
PYTHONPATH=backend python -m unittest discover -v -s backend/tests -p 'test_*.py'
```

See [test report](docs/TEST_REPORT.md) for executed results and environment limitations.

## Documentation

- [Audit report](docs/AUDIT_REPORT.md) · [Architecture gap analysis](docs/ARCHITECTURE_GAP_ANALYSIS.md) · [Execution plan](docs/EXECUTION_PLAN.md) · [Implementation status](docs/IMPLEMENTATION_STATUS.md)
- [Architecture](docs/ARCHITECTURE.md) · [Ingestion pipeline](docs/INGESTION_PIPELINE.md) · [RAG pipeline](docs/RAG_PIPELINE.md) · [Database design](docs/DATABASE_DESIGN.md)
- [API guide](docs/API_GUIDE.md) · [Security notes](docs/SECURITY.md) · [AI evaluation](docs/AI_EVALUATION.md) · [Test report](docs/TEST_REPORT.md)
- [Customer workflow](docs/CUSTOMER_USER_GUIDE.md) · [Known limitations](docs/KNOWN_LIMITATIONS.md)

This checkout has not been verified as production-ready. Review [security notes](docs/SECURITY.md) before exposing the service beyond local development.
