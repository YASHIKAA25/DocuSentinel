# ADR-001: Modular Monolith with Asynchronous Celery Workers

## Status
Accepted

## Context
DocuSentinel serves B2B SaaS compliance teams (20–200 employees). Microservice architectures introduce high operational overhead, distributed transaction failures, network latency, and complex deployments without business justification.

## Decision
Adopt a **modular monolith** in FastAPI with domain modules (`auth`, `organizations`, `workspaces`, `documents`, `controls`, `search`, `rag`, `evidence`, `reports`, `audit`) sharing a single PostgreSQL 16 database, with Celery workers handling CPU/IO heavy background ingestion tasks via Redis.

## Consequences
- Single cohesive codebase with clean domain boundaries.
- ACID transactions across domain boundaries (e.g. evidence approval + audit log).
- Independent horizontal scaling of background workers.
- Zero distributed transaction overhead.
