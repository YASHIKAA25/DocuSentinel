# DocuSentinel — MVP Scope & Boundaries

## 1. Explicitly Included in MVP
1. **Multi-Tenancy & RBAC**:
   - Organization with exactly 1 primary OWNER.
   - Workspaces under organizations.
   - Roles: `OWNER`, `ADMIN`, `COMPLIANCE_MANAGER`, `CONTRIBUTOR`, `REVIEWER`, `VIEWER`.
   - `PLATFORM_OPS` reserved for internal operations only.
   - Separation of duties: `CONTRIBUTOR` cannot approve their own submissions; `REVIEWER` approval/rejection requires mandatory justification.
   - Server-side Redis session registry with 12-hour sliding inactivity timeout and immediate multi-device revocation.
2. **Document Ingestion**:
   - PDF native extraction preserving physical page numbers ($p. X$).
   - Pluggable OCR fallback for scanned PDFs.
   - DOCX structural extraction preserving heading path and paragraph index (no synthetic page numbers).
   - CSV upload for compliance control catalog imports.
   - Chunking (400–800 tokens, 15% overlap) preserving provenance.
3. **Search & RAG**:
   - PostgreSQL lexical FTS (`tsvector` + GIN) and dense vector search (`pgvector` with cosine distance).
   - Reciprocal Rank Fusion (RRF, $k=60$) combining top candidates.
   - Grounded RAG with strict prompt injection containment.
   - Citation validation ensuring document, version, and page/paragraph match actual extracted content.
   - Grounded abstention ("Insufficient Evidence") when retrieved context does not support the query.
   - In-session multi-turn question answering (standalone query resolution).
4. **Evidence Intelligence & Review**:
   - AI-assisted evidence candidate suggestions with provisional matching strength (High, Medium, Low) and explanation.
   - Reviewer queue with Approval/Rejection and mandatory justification comment.
5. **Coverage & Reporting**:
   - Real-time compliance coverage calculations (% covered, in review, gaps).
   - Gap analysis report and Markdown/JSON export.
6. **Audit Trail**:
   - Append-only audit events tracking actor, role, organization, workspace, action, resource, correlation ID, and timestamp.

## 2. Explicitly Deferred (Post-MVP)
- Full visual rendering document version diff.
- Proactive email / external notification webhooks.
- Corpus-wide proactive contradiction scanning.
- Persistent multi-session conversation history across user logins.
- Token streaming / Server-Sent Events (SSE).
- AI document summarization.
- AI-inferred metadata extraction as a mandatory acceptance gate.
- Bundling copyrighted ISO or AICPA text.
