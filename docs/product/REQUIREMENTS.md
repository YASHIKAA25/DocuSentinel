# DocuSentinel — Canonical Requirements Inventory

This document defines the complete 108-requirement inventory for DocuSentinel MVP and post-MVP:
- **Total Requirements**: 108
- **Must-Have (MVP Gate)**: 98
- **Should-Have**: 6
- **Could-Have**: 4

---

## 1. Authentication, Sessions & RBAC (AUTH-001 - AUTH-018)
- **AUTH-001 [Must-Have]**: Email and password registration and login with bcrypt/argon2 hashing.
- **AUTH-002 [Must-Have]**: Server-side session registry with Redis tracking `user_sessions:{user_id}`.
- **AUTH-003 [Must-Have]**: 12-hour sliding inactivity timeout on authenticated activity.
- **AUTH-004 [Must-Have]**: Immediate multi-device session revocation on user logout or password change.
- **AUTH-005 [Must-Have]**: Canonical roles: OWNER, ADMIN, COMPLIANCE_MANAGER, CONTRIBUTOR, REVIEWER, VIEWER.
- **AUTH-006 [Must-Have]**: PLATFORM_OPS identity reserved for internal maintenance only, not invitable.
- **AUTH-007 [Must-Have]**: Single primary Organization OWNER with safe ownership transfer workflow.
- **AUTH-008 [Must-Have]**: Multi-workspace tenancy with strict workspace-level membership validation.
- **AUTH-009 [Must-Have]**: Separation of duties: CONTRIBUTOR cannot approve own evidence submissions.
- **AUTH-010 [Must-Have]**: Mandatory written review justification for REVIEWER approval and rejection.
- **AUTH-011 [Must-Have]**: VIEWER role enforced as strictly read-only across all endpoints.
- **AUTH-012 [Must-Have]**: Password reset flow with short-lived, single-use, cryptographically secure tokens.
- **AUTH-013 [Must-Have]**: Account deactivation immediately revoking all active sessions in Redis.
- **AUTH-014 [Must-Have]**: HttpOnly, Secure, SameSite=Lax session cookies or secure authorization headers.
- **AUTH-015 [Must-Have]**: Brute force protection and IP rate limiting on login and sensitive endpoints.
- **AUTH-016 [Must-Have]**: Fail-closed session validation if Redis registry is unreachable.
- **AUTH-017 [Must-Have]**: Active workspace switching without requiring re-authentication.
- **AUTH-018 [Should-Have]**: Multi-factor authentication (MFA) support using TOTP.

---

## 2. Organization, Workspace & Member Management (ORG-001 - ORG-012)
- **ORG-001 [Must-Have]**: Create organization with unique slug and primary owner assignment.
- **ORG-002 [Must-Have]**: Create workspaces under organizations for project/audit segregation.
- **ORG-003 [Must-Have]**: Invite organization members with designated initial roles.
- **ORG-004 [Must-Have]**: Accept/reject organization invitation workflow.
- **ORG-005 [Must-Have]**: Assign and revoke workspace memberships independently of org membership.
- **ORG-006 [Must-Have]**: Workspace deletion with cascading soft-delete of contained artifacts.
- **ORG-007 [Must-Have]**: Primary ownership transfer restricted to current OWNER.
- **ORG-008 [Must-Have]**: Member deactivation retaining immutable historical audit attribution.
- **ORG-009 [Must-Have]**: Workspace switcher API returning allowed workspaces for active user.
- **ORG-010 [Must-Have]**: Validate workspace access on every request; never trust client workspace ID alone.
- **ORG-011 [Should-Have]**: Organization-level custom branding (name, logo, compliance targets).
- **ORG-012 [Could-Have]**: Enterprise SAML/SSO integration.

---

## 3. Document Lifecycle & Ingestion (DOC-001 - DOC-018)
- **DOC-001 [Must-Have]**: Support PDF document ingestion up to 25MB.
- **DOC-002 [Must-Have]**: Support DOCX document ingestion up to 25MB.
- **DOC-003 [Must-Have]**: File validation checking extension, MIME type, and magic bytes before storage.
- **DOC-004 [Must-Have]**: Secure storage adapter for local filesystem and S3/MinIO compatible object stores.
- **DOC-005 [Must-Have]**: Asynchronous ingestion pipeline via Celery worker with Redis broker.
- **DOC-006 [Must-Have]**: Ingestion status lifecycle: Validating → Parsing → OCR → Chunking → Embedding → Indexing → Ready / Failed.
- **DOC-007 [Must-Have]**: Native text extraction preserving physical page numbers for PDF documents.
- **DOC-008 [Must-Have]**: Scanned page detection and fallback to pluggable OCR adapter (Tesseract).
- **DOC-009 [Must-Have]**: Associating OCR extracted text with physical PDF page numbers.
- **DOC-010 [Must-Have]**: DOCX structural extraction preserving heading path, section, and paragraph index.
- **DOC-011 [Must-Have]**: Prevention of synthetic virtual page numbers for DOCX files.
- **DOC-012 [Must-Have]**: Document versioning allowing new versions while preserving previous version lineage.
- **DOC-013 [Must-Have]**: Document metadata editing (title, document type, description, tags).
- **DOC-014 [Must-Have]**: Document deletion with cascade to chunks and cleanup of stored artifacts.
- **DOC-015 [Must-Have]**: Document reprocessing API to re-extract and re-index upon parser updates.
- **DOC-016 [Must-Have]**: Zip-bomb and malicious XML decompression bombs protection in DOCX parsers.
- **DOC-017 [Must-Have]**: Document chunks API to inspect extracted text and structural provenance.
- **DOC-018 [Should-Have]**: Virus scanning integration via ClamAV adapter before parsing.

---

## 4. Compliance Frameworks & Controls (CTL-001 - CTL-010)
- **CTL-001 [Must-Have]**: Create compliance frameworks (e.g., ISO 27001:2022, SOC 2 Type II).
- **CTL-002 [Must-Have]**: Manual control entry with control ID, title, description, category, and domain.
- **CTL-003 [Must-Have]**: CSV import for compliance controls to avoid bundling proprietary standard text.
- **CTL-004 [Must-Have]**: CSV validation reporting format errors, missing columns, or duplicate control IDs.
- **CTL-005 [Must-Have]**: List, filter, and search controls by framework, category, or domain.
- **CTL-006 [Must-Have]**: Control detail view showing linked evidence mappings and current review status.
- **CTL-007 [Must-Have]**: Edit control attributes (title, description, domain, guidance).
- **CTL-008 [Must-Have]**: Delete control and cascade cleanup of provisional unapproved suggestions.
- **CTL-009 [Must-Have]**: Synthetic demo frameworks and controls seed for development and testing.
- **CTL-010 [Should-Have]**: Control cross-mapping between ISO 27001 and SOC 2 frameworks.

---

## 5. Search Engineering & Retrieval (SRCH-001 - SRCH-012)
- **SRCH-001 [Must-Have]**: PostgreSQL Full-Text Search (tsvector + GIN index) for lexical search.
- **SRCH-002 [Must-Have]**: pgvector dense semantic search using 1536-dimensional embeddings and cosine distance.
- **SRCH-003 [Must-Have]**: Hybrid retrieval fusing lexical and semantic candidates using Reciprocal Rank Fusion (k=60).
- **SRCH-004 [Must-Have]**: Enforce tenant and workspace boundaries in both lexical and vector query stages.
- **SRCH-005 [Must-Have]**: Document type and metadata filters combined with hybrid search.
- **SRCH-006 [Must-Have]**: Search results include exact quoted excerpt, score, match reason, and citation provenance.
- **SRCH-007 [Must-Have]**: Search latency p95 under 1.0 second on realistic workspace datasets.
- **SRCH-008 [Must-Have]**: Pagination and configurable top_k (default 8, max 30) for search results.
- **SRCH-009 [Must-Have]**: Document-aware chunking preserving 400–800 tokens with 15% overlap.
- **SRCH-010 [Must-Have]**: Dimension validation and model version tracking on embeddings.
- **SRCH-011 [Must-Have]**: Re-embedding strategy support when embedding configuration is updated.
- **SRCH-012 [Could-Have]**: Cross-encoder reranking stage for high-precision retrieval.

---

## 6. GenAI, LLM & RAG Intelligence (RAG-001 - RAG-016)
- **RAG-001 [Must-Have]**: Natural language question answering grounded exclusively in retrieved document context.
- **RAG-002 [Must-Have]**: Configurable LLM provider adapter supporting Groq and OpenAI-compatible providers.
- **RAG-003 [Must-Have]**: Strict prompt injection isolation: document text treated as untrusted evidence.
- **RAG-004 [Must-Have]**: In-session conversational context with standalone query resolution for multi-turn questions.
- **RAG-005 [Must-Have]**: Citation verification: referenced doc exists, version valid, page/paragraph matches source text.
- **RAG-006 [Must-Have]**: Physical PDF page number citations ($p. X$) and DOCX structural citations (Heading $\to$ Paragraph).
- **RAG-007 [Must-Have]**: Grounded abstention: Explicit "Insufficient Evidence" when retrieved content is unsupported.
- **RAG-008 [Must-Have]**: Structured output schema validation (JSON schema with answer, confidence, citations).
- **RAG-009 [Must-Have]**: Bounded temperature setting ($0.0 - 0.2$) to reduce sampling variability.
- **RAG-010 [Must-Have]**: Token usage and latency tracking on every LLM inference operation.
- **RAG-011 [Must-Have]**: Safe error handling when LLM provider is down or rate-limited.
- **RAG-012 [Must-Have]**: Evidence allowlist checking: citations must belong to retrieved chunk candidates.
- **RAG-013 [Must-Have]**: In-answer conflict detection if retrieved documents contain contradictory clauses.
- **RAG-014 [Must-Have]**: Never hallucinate citations or invent compliance statements.
- **RAG-015 [Should-Have]**: Offline RAG evaluation benchmark measuring Recall@K, Faithfulness, and Citation Accuracy.
- **RAG-016 [Could-Have]**: Streaming response tokens via Server-Sent Events (SSE).

---

## 7. Evidence Intelligence & Human-in-the-Loop Review (EVD-001 - EVD-012)
- **EVD-001 [Must-Have]**: Automated evidence suggestions matching document chunks to relevant compliance controls.
- **EVD-002 [Must-Have]**: Provisional matching strength indicator (High, Medium, Low) with explanation text.
- **EVD-003 [Must-Have]**: Candidate evidence review queue for compliance reviewers.
- **EVD-004 [Must-Have]**: Separation of duties: Submitter cannot approve their own evidence mapping.
- **EVD-005 [Must-Have]**: Mandatory written justification comment on all Approval and Rejection decisions.
- **EVD-006 [Must-Have]**: Evidence lifecycle: Suggested → Submitted → Approved / Rejected.
- **EVD-007 [Must-Have]**: Link approved evidence to control, document ID, version number, and physical/structural chunk.
- **EVD-008 [Must-Have]**: Manual evidence mapping: User can select a chunk and manually link it to a control.
- **EVD-009 [Must-Have]**: Evidence status flags if underlying document version is superseded.
- **EVD-010 [Must-Have]**: Filter evidence queue by control, framework, status, and confidence level.
- **EVD-011 [Must-Have]**: Review audit logging recording actor, decision, justification, and timestamp.
- **EVD-012 [Should-Have]**: Batch review actions with individualized justification confirmation.

---

## 8. Compliance Coverage & Reports (REP-001 - REP-006)
- **REP-001 [Must-Have]**: Real-time compliance coverage calculations (Total, Covered, In-Review, Gaps, % Coverage).
- **REP-002 [Must-Have]**: Framework-specific coverage breakdowns (ISO 27001 vs. SOC 2).
- **REP-003 [Must-Have]**: Compliance gap analysis report listing all controls lacking approved evidence.
- **REP-004 [Must-Have]**: Export compliance report to Markdown (.md) with full evidence citations.
- **REP-005 [Must-Have]**: Export compliance report to JSON for programmatic ingestion.
- **REP-006 [Must-Have]**: Derived coverage statistics computed from persisted records, never fabricated counters.

---

## 9. Audit Trail & Security Controls (SEC-001 - SEC-014)
- **SEC-001 [Must-Have]**: Append-only audit log recording every security-relevant event.
- **SEC-002 [Must-Have]**: Audit fields: Actor ID, Actor Email, Role, Org ID, Workspace ID, Action, Resource, Outcome, Correlation ID, Timestamp.
- **SEC-003 [Must-Have]**: Correlation ID propagated from HTTP request headers through Celery background tasks.
- **SEC-004 [Must-Have]**: Audit queries filterable by actor, action, resource type, date range, and outcome.
- **SEC-005 [Must-Have]**: Never log passwords, session secrets, API keys, or confidential document bodies in logs.
- **SEC-006 [Must-Have]**: Database Row-Level Security (RLS) enforcement on tenant-scoped tables.
- **SEC-007 [Must-Have]**: Tenant context established per database session and safely cleaned upon pool return.
- **SEC-008 [Must-Have]**: Input sanitization against path traversal in filenames and storage keys.
- **SEC-009 [Must-Have]**: CORS configuration strictly bounded to allowed origins.
- **SEC-010 [Must-Have]**: SQL injection prevention via parameterized SQLAlchemy queries.
- **SEC-011 [Must-Have]**: Health (`/health`) and Readiness (`/ready`) endpoints verifying PostgreSQL and Redis.
- **SEC-012 [Must-Have]**: Secure storage keys utilizing random UUIDs rather than original user filenames.
- **SEC-013 [Must-Have]**: Security tests verifying cross-tenant IDOR resistance on all endpoints.
- **SEC-014 [Could-Have]**: Cryptographic tamper-evident hash chaining for audit log records.
