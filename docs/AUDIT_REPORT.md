# DocuSentinel Repository Audit

Audit date: 2026-11-25 (Asia/Calcutta). Repository root: `C:\Users\yashi\OneDrive\Desktop\recents\docusentinel`.

## Scope and verification

Read the root README, Compose configuration, backend requirements, FastAPI entry point, configuration/database/security modules, ORM models, document storage/parsing/chunking/embedding/search/RAG/ingestion/evidence/report/auth services, API routers, and backend tests. Ran the existing backend unittest suite. Did not read `.env`.

This directory has no `.git` metadata, so Git status and existing diffs cannot be inspected. Python 3.11.9 is available. Docker, PostgreSQL and Redis command line tools were not found; `frontend/node_modules` exists. Tests run: 19, passed: 19. Runtime, live provider, DB, Redis, and frontend checks were not run in the initial audit.

## Findings

| Capability | Status | Evidence and actual behavior | Gap / priority |
|---|---|---|---|
| Backend/API structure | IMPLEMENTED | `backend/main.py`; routers under `backend/api/v1`; domain modules under services/models/schemas. | Legacy endpoints and direct DB queries remain in `main.py`; P2. |
| API contracts/versioning | PARTIAL | Pydantic schemas and `/api/v1` routers exist. | Some unversioned health routes; error formats differ, pagination responses are bare lists; P2. |
| Database/session lifecycle | PARTIAL | `core/database.py` creates pooled SQLAlchemy engine and closes request sessions. | Startup uses `create_all` and ad hoc additive DDL, no migration history; P1. |
| Authentication/session | PARTIAL | Redis session registry, password login, cookies and session revocation exist. | Passwords use salted SHA-256 instead of a password KDF; cookie `secure=False`; local dev principal fallback; P1. |
| Authorization/tenant isolation | BROKEN | `core/security.py` roles; individual endpoints/services query records. Search, evidence, controls, reports, findings and document detail paths contain broad or missing scope filters. | Workspace/org cross-access possible; runtime demo flag can activate static OWNER fallback when no LLM key; P0. |
| Upload/storage | PARTIAL | `services/storage.py` extension/MIME checks, streaming size limit, random names, checksum, PDF signature. | Local filesystem only; other formats lack signature checks; upload id for replacement is not consistently scoped; no malware scan; P1. |
| Parsing/provenance | PARTIAL | `services/parsing.py` supports PDF, DOCX, CSV, XLSX, images and text; physical PDF pages and DOCX structure retained. | PDF OCR only tries embedded images and does not render pages; parser catches broad errors and serializes details; tables in DOCX are not extracted; P1. |
| Chunking | IMPLEMENTED | `SemanticChunker` preserves page/heading/structural coordinates and table boundaries. | Token budget is word-count proxy/character limit; P2. |
| Embeddings/vector index | PARTIAL | `EmbeddingService` uses deterministic hash vectors; stored in pgvector column fixed at 1536 dimensions. | Not semantic production embeddings; vector model/config can mismatch schema; no vector index declared; P1. |
| Hybrid retrieval | PARTIAL | `SearchService` implements keyword overlap + cosine ranking and RRF. | Loads all tenant rows and does Python ranking; does not query PostgreSQL FTS despite `tsvector` column; scalability/quality are limited; P1. |
| RAG/citations | PARTIAL | `GroundedRAGService` passes retrieved excerpts, rejects unknown citation IDs, abstains on low retrieval and provider errors. | Fixed retrieval gate compares fused score with embedding threshold; malformed model output can produce weak fallback citations; no query/generation evaluation suite; P1. |
| Groq/provider integration | PARTIAL | OpenAI-compatible HTTP adapter, timeout, JSON mode and no-key fallback in `services/llm.py`. | No live verification or retries; provider exception details logged; no provider-specific schema enforcement; P2. |
| Async ingestion/jobs | PARTIAL | Celery task, retries, late ack, task state, and sync fallback exist. | API falls back to synchronous heavy processing; duplicate/retry state races and DB transactions across stages; limited job status endpoint/recovery; P1. |
| Cross-document analysis | PARTIAL | Version compare and deterministic compliance rule engine exist. | No verified generalized claim extraction, contradiction/staleness pipeline; P2. |
| Requirements/evidence/review | PARTIAL | Framework/control/evidence models, candidate suggestions, review justification, separation-of-duties logic and audit events exist. | Candidate matching scans all chunks; scoping and reviewer authorization are inconsistent; P0. |
| Reporting | BROKEN | `ReportService` generates coverage/gap reports and Markdown. | Queries controls/mappings/frameworks globally without tenant/workspace filters; P0. |
| Observability | PARTIAL | Request ID and process-time middleware; basic logs and audit events. | Not structured JSON, no metrics/traces, requests may log sensitive exception strings; P2. |
| Evaluation/tests | PARTIAL | 19 focused unittest cases pass. | No DB-backed integration, API security, end-to-end, RAG quality, load, or live provider tests observed; P1. |
| Runtime/Linux | PARTIAL | Compose has DB/Redis/API/worker/frontend and README commands. | Docker absent in this session; Compose and Linux execution not verified; no Alembic config/migrations observed; P1. |

## Initial test result

Command: `PYTHONPATH=backend python -m unittest discover -v -s backend/tests -p 'test_*.py'` (PowerShell equivalent recorded in `AGENTS.md`). Result: 19 tests passed in 0.051 seconds.

## Highest-priority verified risks

1. Tenant/workspace data scoping is not consistently enforced in SQL queries and per-ID access.
2. Coverage and report calculations operate on all tenants' records.
3. Demo OWNER identity fallback is triggered by `runtime_demo_mode`, which also becomes true when an API key is missing.
4. Evidence review service checks submitter and comment but relies on route-level role checks and does not itself scope mappings to the principal's workspace.
5. Startup schema mutation is not tracked by Alembic migrations.

See `ARCHITECTURE_GAP_ANALYSIS.md` for remediation sequence and `IMPLEMENTATION_STATUS.md` for changes and verification after this audit.

## Post-audit implementation and verification

The implementation pass added reusable workspace/organization SQL scoping and applied it to documents, search, controls, evidence mappings/candidates/reviews, comparisons, reports, audit listing, and legacy finding routes. Document/evidence per-ID operations now validate scope and source relationships. Organization member listing is workspace-scoped; global account deactivation is rejected when the account belongs to another workspace or organization. Missing provider credentials no longer trigger demo OWNER authentication outside development; synthetic seeding is development-only and auth cookies are Secure outside development. Legacy finding review now requires an authorized role and written justification and records a review plus audit event.

Regression suite result after changes: 25/25 backend unit tests passed. FastAPI module import succeeded. Frontend TypeScript and ESLint direct-binary checks passed; npm scripts could not find `.bin` shims. The RAG service's comparison of RRF scores to an embedding threshold was removed and covered by a focused test. SQL isolation behavior is tested by compiling SQL expressions, not by a live multi-tenant database. Remaining unverified items and security gaps are in `IMPLEMENTATION_STATUS.md` and `KNOWN_LIMITATIONS.md`.
