# Architecture Gap Analysis

## Current shape

DocuSentinel is a Python modular monolith: FastAPI routes call service modules, SQLAlchemy persists documents, versions, chunks, controls, evidence, and audit events, local disk stores uploaded files, and Celery/Redis can process ingestion jobs. PostgreSQL/pgvector is the intended database. The frontend is a Next.js workspace app.

## Gaps against the product objective

| Area | Current design | Required next step | Priority |
|---|---|---|---|
| Tenant boundary | Organization/workspace IDs exist; shared scope is now used by core document, evidence, report, comparison, and audit queries. | Apply and verify the scope across every organization/member/legacy endpoint and add live multi-tenant DB tests. | P0 |
| Authentication | Redis sessions and role strings; demo fallback in dependency. | Restrict demo identity to explicit local development configuration, use a password KDF, secure cookies outside local HTTP. | P0 |
| Persistence evolution | `create_all` plus additive SQL at startup. | Introduce reviewed Alembic revisions and upgrade tests before production data. | P1 |
| Retrieval | In-memory full scan, hash embeddings, overlap lexical score. | Move lexical ranking to PostgreSQL FTS and vector ranking to pgvector; use scoped candidate queries and evaluated model embeddings. | P1 |
| Ingestion | Celery exists but API synchronously processes on enqueue error. | Persist job transitions and bounded retries; expose job status; make API fallback configurable for local demo only. | P1 |
| Evidence lifecycle | Human review and audit records exist; mapping sources are scoped and validated. | Add live cross-tenant integration tests and harden remaining review/legacy endpoints. | P1 |
| Storage | Tenant-named local directories. | Add durable object storage adapter, retention/deletion workflow, malware scanning and authorization for downloads. | P1 |
| OCR | Optional Tesseract extraction from images/embedded PDF images. | Render sparse PDF pages and OCR with bounded resources; clearly keep needs-review when unavailable. | P2 |
| Observability | Request ID and basic logs. | Add redacted structured logs, job correlation, metrics, and trace instrumentation. | P2 |
| Quality | Unit tests for helpers and rules. | Add database/API tenant-security integration tests, deterministic retrieval fixtures, and labeled RAG evaluation. | P1 |
| Operations | Docker Compose development stack. | Validate Linux container builds, migrations, health/readiness, backups, failure recovery, and deployment security. | P1 |

## Target architecture

```mermaid
flowchart LR
  U[Browser / HTTP client] --> API[FastAPI API v1]
  API --> Auth[Session auth and workspace scope]
  API --> S[Application services]
  S --> DB[(PostgreSQL + pgvector + FTS)]
  S --> Obj[Local object storage today / S3 adapter next]
  S --> Q[Redis queue]
  Q --> W[Celery ingestion worker]
  W --> Parse[Parser, OCR, chunker, embeddings]
  Parse --> DB
  S --> LLM[Groq compatible provider]
  S --> Audit[Evidence review and audit trail]
  Audit --> DB
```

The current implementation only partially realizes this target. In particular, Redis-backed task dispatch is available but synchronous fallback remains, and retrieval uses Python scoring instead of database FTS/vector indexes.

## Safe migration sequence

1. Correct tenant scoping and explicit demo-mode boundaries without changing table structure.
2. Add regression tests for route/service scope and report isolation.
3. Establish Alembic baseline from the actual schema; do not auto-upgrade or rewrite existing databases until a backup and migration review are available.
4. Migrate search incrementally to indexed Postgres queries, keeping the current result schema.
5. Add object storage and worker reliability behind interfaces; preserve local demo adapter.

No schema migration was performed in this execution.
