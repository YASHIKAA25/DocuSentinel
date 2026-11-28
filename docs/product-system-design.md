# DocuSentinel — Product System Design

## What the product is

DocuSentinel is an evidence-first document intelligence workspace for compliance and operations teams.

It turns a folder of contracts, policies, and document versions into four useful outcomes:

1. Documents become searchable and explainable.
2. AI answers are grounded in exact document evidence.
3. Compliance risk and version changes become reviewable work.
4. Every human decision becomes traceable for audit and learning.

The product is not just a chatbot. The core promise is:

> Find the right evidence, understand the risk, make the decision, and prove how it was made.

## The main user loop

```mermaid
flowchart LR
    U[Compliance or legal team] --> D[Document workspace]
    D --> I[Upload and validate]
    I --> V[Version and metadata]
    V --> X[OCR and clause extraction]
    X --> C[Chunk, tag, and preserve page evidence]
    C --> E[Embeddings and hybrid search index]

    E --> S[Search evidence]
    E --> A[AI Analyst]
    A --> Q[Grounded answer with citations]

    V --> P[Policy evaluation]
    P --> F[Compliance findings]
    V --> M[Semantic version comparison]
    M --> F

    Q --> R[Review queue]
    F --> R
    R --> H[Human decision]
    H --> T[Decision, owner, comment, due date]
    T --> L[Immutable audit log]
    T --> K[Evaluation and quality feedback]
    K --> A
    K --> P
```

## System architecture

```mermaid
flowchart TB
    subgraph Client[User experience]
        WEB[Next.js web app]
        CMD[Command palette and navigation]
    end

    subgraph API[Application services]
        ROUTER[FastAPI API]
        AUTH[Authentication and tenant authorization]
        JOBS[Celery ingestion and evaluation workers]
        AI[Groq or approved model provider]
    end

    subgraph Data[Trusted data layer]
        DB[(PostgreSQL + pgvector)]
        OBJECT[(Document object storage)]
        QUEUE[(Redis queue and cache)]
        AUDIT[(Append-only audit events)]
    end

    WEB --> ROUTER
    CMD --> WEB
    ROUTER --> AUTH
    ROUTER --> DB
    ROUTER --> OBJECT
    ROUTER --> QUEUE
    QUEUE --> JOBS
    JOBS --> OBJECT
    JOBS --> DB
    ROUTER --> AI
    AI --> ROUTER
    DB --> AUDIT
    ROUTER --> AUDIT
```

## What every frontend page does

| Page | Job to be done | Primary next action |
| --- | --- | --- |
| Dashboard | See workspace health, risk, throughput, and urgent work at a glance | Upload a document or open the review queue |
| Documents | Upload, browse, filter, and inspect document versions | Open a document or start ingestion |
| Document detail | Read page-level content, metadata, clauses, and processing history | Inspect evidence or compare a version |
| AI Analyst | Ask questions about the workspace using grounded evidence | Ask a question and open a citation |
| Compliance | Explore policy coverage and findings by severity | Open a finding for review |
| Compare | Understand semantic changes between document versions | Send a meaningful change to review |
| Search | Find clauses and evidence across the workspace | Open the source document and page |
| Reviews | Give an authorized human decision to a finding | Approve, reject, assign, or request follow-up |
| Evaluations | Measure extraction, retrieval, citation, and answer quality | Investigate a regression or run an evaluation |
| Audit Logs | Prove who did what and when | Inspect an event trail or export it |
| Settings | Configure provider, workspace, policies, and access controls | Save a safe workspace configuration |

## First-time user flow

```mermaid
journey
    title First session in DocuSentinel
    section Understand
      Open Dashboard: 5: User
      Read the four-step product loop: 5: User
    section Ingest
      Upload a contract: 4: User
      Wait for extraction and indexing: 3: System
    section Explore
      Open document and page evidence: 5: User
      Ask AI Analyst a question: 5: User
      Verify citations: 5: User
    section Decide
      Open compliance finding: 4: User
      Approve or assign review: 4: User
      See the decision in Audit Logs: 5: User
```

## Product rules

- Every AI answer must show the document, page, and clause evidence behind it.
- A model suggestion is never the final compliance decision; an authorized human owns the decision.
- Every finding has a lifecycle: detected → assigned → reviewed → decided → audited.
- Every document has versions, ingestion status, source metadata, and retention rules.
- Search and AI must respect workspace and document permissions.
- Evaluation is part of the product: changes to extraction, retrieval, or prompts must be measurable.

## Current prototype versus product target

The current frontend is a polished, seeded vertical slice with demo fixtures and a server-side Groq analyst route. The product target needs real authentication, tenant isolation, document storage, OCR/extraction, vector retrieval, policy evaluation, review APIs, audit persistence, and production observability behind the same experience.

The best first production milestone is one complete workflow:

> Upload one contract → extract one policy set → surface one finding → approve/reject it → show the complete evidence and audit trail.

Once this loop is real and reliable, the rest of the pages can grow around it without becoming disconnected dashboards.
