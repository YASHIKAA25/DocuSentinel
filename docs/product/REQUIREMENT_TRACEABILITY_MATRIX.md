# Requirement Traceability Matrix (RTM) — 98 Must-Have Requirements

| Req ID | Module | API Endpoint / Interface | Data Model | Test File |
|---|---|---|---|---|
| AUTH-001 | Auth | `POST /api/v1/auth/register`, `/login` | `User`, `SessionRecord` | `tests/test_rbac.py` |
| AUTH-002 | Auth | Redis `user_sessions:{user_id}` | `SessionRecord` | `tests/test_session.py` |
| AUTH-003 | Auth | Inactivity middleware (12h sliding) | `SessionRecord` | `tests/test_session.py` |
| AUTH-004 | Auth | `POST /api/v1/auth/logout` | Redis Registry | `tests/test_session.py` |
| AUTH-005 | RBAC | Role dependency `require_role()` | `WorkspaceMembership` | `tests/test_rbac.py` |
| AUTH-006 | RBAC | Role enforcement check | `WorkspaceMembership` | `tests/test_rbac.py` |
| AUTH-007 | Auth | `POST /api/v1/organizations/{id}/transfer-owner` | `Organization` | `tests/test_rbac.py` |
| AUTH-008 | Multi-Tenancy | `GET /api/v1/workspaces/current` | `WorkspaceMembership` | `tests/test_rbac.py` |
| AUTH-009 | RBAC | `PATCH /api/v1/evidence/reviews/{id}` | `EvidenceReview` | `tests/test_evidence.py` |
| AUTH-010 | RBAC | `PATCH /api/v1/evidence/reviews/{id}` | `EvidenceReview` | `tests/test_evidence.py` |
| AUTH-011 | RBAC | Role permissions matrix | `WorkspaceMembership` | `tests/test_rbac.py` |
| AUTH-012 | Auth | `POST /api/v1/auth/reset-password` | `User` | `tests/test_rbac.py` |
| AUTH-013 | Auth | `POST /api/v1/members/{id}/deactivate` | `OrganizationMembership` | `tests/test_session.py` |
| AUTH-014 | Auth | Cookie/Bearer dependency | `SessionRecord` | `tests/test_session.py` |
| AUTH-015 | Auth | Rate limit middleware | Redis Rate Limiter | `tests/test_rbac.py` |
| AUTH-016 | Auth | Session registry fallback | Redis Client | `tests/test_session.py` |
| AUTH-017 | Auth | `POST /api/v1/auth/switch-workspace` | `SessionRecord` | `tests/test_rbac.py` |
| ORG-001 | Organizations | `POST /api/v1/organizations` | `Organization` | `tests/test_services.py` |
| ORG-002 | Workspaces | `POST /api/v1/workspaces` | `Workspace` | `tests/test_services.py` |
| ORG-003 | Members | `POST /api/v1/organizations/{id}/invites` | `OrganizationMembership` | `tests/test_rbac.py` |
| ORG-004 | Members | `POST /api/v1/invites/{id}/accept` | `OrganizationMembership` | `tests/test_rbac.py` |
| ORG-005 | Workspaces | `POST /api/v1/workspaces/{id}/members` | `WorkspaceMembership` | `tests/test_rbac.py` |
| ORG-006 | Workspaces | `DELETE /api/v1/workspaces/{id}` | `Workspace` | `tests/test_services.py` |
| ORG-007 | Organizations | `POST /api/v1/organizations/{id}/transfer-owner` | `Organization` | `tests/test_rbac.py` |
| ORG-008 | Members | `POST /api/v1/members/{id}/deactivate` | `OrganizationMembership` | `tests/test_rbac.py` |
| ORG-009 | Workspaces | `GET /api/v1/workspaces` | `Workspace` | `tests/test_services.py` |
| ORG-010 | Multi-Tenancy | Tenant validation dependency | `WorkspaceMembership` | `tests/test_rbac.py` |
| DOC-001 | Ingestion | `POST /api/v1/documents` (PDF) | `Document`, `DocumentVersion` | `tests/test_parsing.py` |
| DOC-002 | Ingestion | `POST /api/v1/documents` (DOCX) | `Document`, `DocumentVersion` | `tests/test_parsing.py` |
| DOC-003 | Ingestion | Magic bytes validation | Storage Service | `tests/test_parsing.py` |
| DOC-004 | Storage | Object storage adapter | Local/S3 Adapter | `tests/test_services.py` |
| DOC-005 | Workers | `process_document_version.delay()` | `DocumentProcessingJob` | `tests/test_services.py` |
| DOC-006 | Ingestion | Ingestion lifecycle state | `DocumentProcessingJob` | `tests/test_services.py` |
| DOC-007 | Parsing | PyMuPDF text extractor | `DocumentChunk` | `tests/test_parsing.py` |
| DOC-008 | OCR | Tesseract OCR adapter | `DocumentChunk` | `tests/test_parsing.py` |
| DOC-009 | Parsing | Page provenance association | `DocumentChunk` | `tests/test_parsing.py` |
| DOC-010 | Parsing | DOCX structural extractor | `DocumentChunk` | `tests/test_parsing.py` |
| DOC-011 | Parsing | Prevent virtual pages in DOCX | `DocumentChunk` | `tests/test_parsing.py` |
| DOC-012 | Documents | `POST /api/v1/documents/{id}/versions` | `DocumentVersion` | `tests/test_services.py` |
| DOC-013 | Documents | `PATCH /api/v1/documents/{id}` | `Document` | `tests/test_services.py` |
| DOC-014 | Documents | `DELETE /api/v1/documents/{id}` | `Document` | `tests/test_services.py` |
| DOC-015 | Documents | `POST /api/v1/documents/{id}/reprocess` | `DocumentProcessingJob` | `tests/test_services.py` |
| DOC-016 | Ingestion | Decompression bomb protection | Document Parser | `tests/test_parsing.py` |
| DOC-017 | Documents | `GET /api/v1/documents/{id}/chunks` | `DocumentChunk` | `tests/test_parsing.py` |
| CTL-001 | Controls | `POST /api/v1/frameworks` | `Framework` | `tests/test_services.py` |
| CTL-002 | Controls | `POST /api/v1/controls` | `Control` | `tests/test_services.py` |
| CTL-003 | Controls | `POST /api/v1/controls/import-csv` | `Control` | `tests/test_services.py` |
| CTL-004 | Controls | CSV validation logic | Control Service | `tests/test_services.py` |
| CTL-005 | Controls | `GET /api/v1/controls` | `Control` | `tests/test_services.py` |
| CTL-006 | Controls | `GET /api/v1/controls/{id}` | `Control` | `tests/test_services.py` |
| CTL-007 | Controls | `PATCH /api/v1/controls/{id}` | `Control` | `tests/test_services.py` |
| CTL-008 | Controls | `DELETE /api/v1/controls/{id}` | `Control` | `tests/test_services.py` |
| CTL-009 | Controls | Seed service | `Framework`, `Control` | `tests/test_services.py` |
| SRCH-001 | Search | PostgreSQL `tsvector` + GIN | `DocumentChunk` | `tests/test_search_rrf.py` |
| SRCH-002 | Search | pgvector cosine similarity | `DocumentChunk` | `tests/test_search_rrf.py` |
| SRCH-003 | Search | RRF ranking ($k=60$) | Search Service | `tests/test_search_rrf.py` |
| SRCH-004 | Search | Tenant/Workspace filter | Search Service | `tests/test_search_rrf.py` |
| SRCH-005 | Search | Document type metadata filters | Search Service | `tests/test_search_rrf.py` |
| SRCH-006 | Search | Exact excerpts & citations | Search Service | `tests/test_search_rrf.py` |
| SRCH-007 | Search | Search performance index | Search Service | `tests/test_search_rrf.py` |
| SRCH-008 | Search | `POST /api/v1/search` pagination | Search Service | `tests/test_search_rrf.py` |
| SRCH-009 | Chunking | 400-800 token chunker | Semantic Chunker | `tests/test_parsing.py` |
| SRCH-010 | Embeddings | Embedding dimension check | Embedding Service | `tests/test_search_rrf.py` |
| SRCH-011 | Embeddings | Model version tracking | Embedding Service | `tests/test_search_rrf.py` |
| RAG-001 | RAG | `POST /api/v1/rag/ask` | `DocumentChunk` | `tests/test_citation.py` |
| RAG-002 | RAG | LLM Provider adapter | LLM Adapter | `tests/test_citation.py` |
| RAG-003 | Security | Prompt injection wrap/isolate | Governance Service | `tests/test_citation.py` |
| RAG-004 | RAG | In-session query rewriter | RAG Service | `tests/test_citation.py` |
| RAG-005 | RAG | Citation verification engine | RAG Service | `tests/test_citation.py` |
| RAG-006 | RAG | PDF page / DOCX heading format | Citation Validator | `tests/test_citation.py` |
| RAG-007 | RAG | Grounded abstention logic | RAG Service | `tests/test_citation.py` |
| RAG-008 | RAG | Structured JSON output validator | RAG Service | `tests/test_citation.py` |
| RAG-009 | RAG | Low temperature ($0.1$) configuration | Config Service | `tests/test_citation.py` |
| RAG-010 | RAG | Token & latency metrics tracking | Audit Service | `tests/test_citation.py` |
| RAG-011 | RAG | Provider error resilience | LLM Provider | `tests/test_citation.py` |
| RAG-012 | RAG | Evidence candidate allowlist | RAG Service | `tests/test_citation.py` |
| RAG-013 | RAG | In-answer conflict detection | RAG Service | `tests/test_citation.py` |
| RAG-014 | RAG | Zero hallucination check | RAG Service | `tests/test_citation.py` |
| EVD-001 | Evidence | `POST /api/v1/evidence/suggest` | `EvidenceCandidate` | `tests/test_evidence.py` |
| EVD-002 | Evidence | Provisional confidence (H/M/L) | `EvidenceCandidate` | `tests/test_evidence.py` |
| EVD-003 | Evidence | `GET /api/v1/evidence/candidates` | `EvidenceCandidate` | `tests/test_evidence.py` |
| EVD-004 | Evidence | Separation of duties check | `EvidenceReview` | `tests/test_evidence.py` |
| EVD-005 | Evidence | Mandatory comment validator | `EvidenceReview` | `tests/test_evidence.py` |
| EVD-006 | Evidence | Evidence lifecycle state machine | `EvidenceMapping` | `tests/test_evidence.py` |
| EVD-007 | Evidence | Full provenance linkage | `EvidenceMapping` | `tests/test_evidence.py` |
| EVD-008 | Evidence | `POST /api/v1/evidence/mappings` | `EvidenceMapping` | `tests/test_evidence.py` |
| EVD-009 | Evidence | Superseded document version check | `EvidenceMapping` | `tests/test_evidence.py` |
| EVD-010 | Evidence | Evidence filter query | `EvidenceCandidate` | `tests/test_evidence.py` |
| EVD-011 | Evidence | Review audit event logging | `AuditEvent` | `tests/test_evidence.py` |
| REP-001 | Reports | `GET /api/v1/reports/coverage` | `Control`, `EvidenceMapping` | `tests/test_services.py` |
| REP-002 | Reports | Framework breakdown calculation | `Control`, `EvidenceMapping` | `tests/test_services.py` |
| REP-003 | Reports | `GET /api/v1/reports/gaps` | `Control`, `EvidenceMapping` | `tests/test_services.py` |
| REP-004 | Reports | `GET /api/v1/reports/export.md` | Report Service | `tests/test_services.py` |
| REP-005 | Reports | `GET /api/v1/reports/export.json` | Report Service | `tests/test_services.py` |
| REP-006 | Reports | Persisted record math | Report Service | `tests/test_services.py` |
| SEC-001 | Audit | `POST /api/v1/audit` | `AuditEvent` | `tests/test_services.py` |
| SEC-002 | Audit | Structured event schema | `AuditEvent` | `tests/test_services.py` |
| SEC-003 | Audit | Correlation ID header middleware | Request Context | `tests/test_services.py` |
| SEC-004 | Audit | `GET /api/v1/audit` filters | `AuditEvent` | `tests/test_services.py` |
| SEC-005 | Security | PII/credential masking | Logger | `tests/test_services.py` |
| SEC-006 | Security | Tenant context in DB queries | SQLAlchemy Filter | `tests/test_rbac.py` |
| SEC-007 | Security | Clean DB context on pool return | Database Session | `tests/test_rbac.py` |
| SEC-008 | Security | Path traversal sanitization | Storage Service | `tests/test_parsing.py` |
| SEC-009 | Security | CORS origin allowlist | FastAPI App | `tests/test_services.py` |
| SEC-010 | Security | Parameterized SQL queries | SQLAlchemy ORM | `tests/test_services.py` |
| SEC-011 | Security | `/health` & `/ready` probes | System Status | `tests/test_services.py` |
| SEC-012 | Security | UUID storage destination keys | Storage Service | `tests/test_services.py` |
| SEC-013 | Security | Cross-tenant IDOR protection | Security Dependency | `tests/test_rbac.py` |
