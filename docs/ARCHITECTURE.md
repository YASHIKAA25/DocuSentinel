# Current Architecture

DocuSentinel is a modular monolith. FastAPI endpoints in `backend/api/v1` validate requests and call service modules. SQLAlchemy models persist identity, workspaces, documents, versions, chunks, controls, evidence, and audit records. Uploaded files use local filesystem storage. Redis is used for sessions and as the Celery broker; Celery ingestion is separate from API request handling when dispatch succeeds. Groq is accessed through an OpenAI-compatible HTTP adapter.

```mermaid
flowchart LR
  Client --> API[FastAPI /api/v1]
  API --> Auth[Redis session + role checks]
  API --> Services[Domain services]
  Services --> PG[(PostgreSQL / pgvector)]
  Services --> FS[Local file storage]
  Services --> Redis[(Redis)]
  Redis --> Worker[Celery ingestion worker]
  Worker --> Parse[Parse / chunk / embed]
  Parse --> PG
  Services --> Groq[Optional Groq API]
```

## Ingestion flow

```mermaid
sequenceDiagram
  participant C as Client
  participant A as FastAPI
  participant F as Local storage
  participant D as PostgreSQL
  participant R as Redis/Celery
  participant W as Worker
  C->>A: multipart document upload
  A->>F: validate and save bounded file
  A->>D: document, version, queued job, audit event
  A->>R: enqueue process_document_version
  R->>W: deliver version and tenant IDs
  W->>D: parse, chunk, deterministic embedding, findings, ready status
```

If enqueue fails, the upload endpoint currently falls back to synchronous processing. This is useful for local setup but can block a request; it is not a production job guarantee.

## RAG flow

```mermaid
sequenceDiagram
  participant C as Client
  participant A as API
  participant S as SearchService
  participant DB as PostgreSQL
  participant L as LLMProvider
  C->>A: query + optional conversation history
  A->>S: scoped query and top_k
  S->>DB: fetch ready chunks in workspace scope
  S->>S: lexical overlap + hash-vector cosine + RRF
  S-->>A: ranked excerpts and citations
  A->>L: bounded evidence prompt (if configured)
  L-->>A: JSON answer and citation IDs or empty fallback
  A->>A: validate IDs and abstain when unsupported
  A-->>C: answer, citations, confidence, mode
```

The current retrieval scores in Python after fetching the scoped chunk set; it does not use PostgreSQL FTS ranking or a pgvector index yet.

## Evidence review lifecycle

```mermaid
stateDiagram-v2
  [*] --> Suggested: similarity candidate
  Suggested --> PendingReview: contributor submits mapping
  PendingReview --> Approved: reviewer + justification
  PendingReview --> Rejected: reviewer + justification
  Approved --> [*]
  Rejected --> [*]
```

Candidate suggestions are not approvals. Review paths record the decision and audit event; self-approval is rejected by the evidence service.

## Deployment

```mermaid
flowchart TB
  Browser --> Frontend[Next.js]
  Frontend --> API[FastAPI container]
  API --> DB[(Postgres + pgvector)]
  API --> Redis[(Redis)]
  API --> Storage[Mounted local storage]
  Redis --> Worker[Celery container]
  Worker --> DB
  Worker --> Storage
  API -. optional outbound .-> Groq[Groq API]
```

`docker-compose.yml` describes this local topology. It was not run in this session because Docker is unavailable.
