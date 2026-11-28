# DocuSentinel — High-Level Design (HLD)

## 1. System Overview
DocuSentinel is built as a **modular monolith** with asynchronous Celery background workers.
- **Frontend**: Next.js 16 (React 19, TypeScript, Tailwind CSS, Lucide Icons)
- **API Server**: FastAPI (Python 3.11, Pydantic v2, SQLAlchemy 2.0)
- **Database**: PostgreSQL 16 with `pgvector` and Full-Text Search (`tsvector` + GIN)
- **Session Registry & Task Queue Broker**: Redis 7
- **Background Worker**: Celery 5.4 for document ingestion, parsing, OCR, and embedding pipelines
- **Object Storage**: Local filesystem adapter with S3/MinIO compatible abstraction
- **LLM / RAG Engine**: Provider abstraction with Groq (Llama 3.3 70B) and deterministic fallback

## 2. Multi-Tenancy Architecture
- Strict relational tenancy: `organizations` $\to$ `workspaces` $\to$ `workspace_memberships`.
- Every sensitive query filters by `organization_id` and `workspace_id`.
- Canonical roles: `OWNER`, `ADMIN`, `COMPLIANCE_MANAGER`, `CONTRIBUTOR`, `REVIEWER`, `VIEWER`.
- Separation of duties:
  - `CONTRIBUTOR` maps evidence to controls.
  - `REVIEWER` / `COMPLIANCE_MANAGER` / `OWNER` / `ADMIN` inspects and approves.
  - Submitter CANNOT approve their own evidence mappings.
  - Approvals and rejections require mandatory written justification comments.

## 3. Ingestion & Search Pipeline
1. **Upload**: Stream upload directly to object storage with SHA-256 digest and magic byte verification.
2. **Parsing**:
   - PDF: Native text extraction using PyMuPDF preserving physical page numbers ($p. X$).
   - Scanned PDF detection: Automatic fallback to Tesseract OCR associating text with physical pages.
   - DOCX: Heading hierarchy, section, and paragraph indexing (no synthetic virtual page numbers).
3. **Chunking**: Document-aware chunker (400–800 tokens, 15% overlap) preserving page, heading, and structural location.
4. **Embeddings & Lexical Search**:
   - Dense vector: 1536-dimensional embeddings indexed via pgvector.
   - Lexical FTS: PostgreSQL `tsvector` with English stemming indexed via GIN.
   - Retrieval Fusion: Reciprocal Rank Fusion (RRF, $k=60$):
     $$\text{RRF}(d) = \sum_{m \in \{\text{lexical}, \text{vector}\}} \frac{1}{60 + \text{rank}_m(d)}$$

## 4. Grounded RAG & Evidence Review
- Document content is wrapped in `<untrusted_document_evidence>` delimiters to isolate prompt injection.
- LLM outputs structured JSON containing answer, confidence score, and citation IDs.
- Citation Validator independently verifies:
  1. Referenced document belongs to active workspace.
  2. Version number is current or specified.
  3. Physical page or DOCX structural heading exists.
  4. Quoted excerpt matches stored chunk text.
- If citations are invalid or evidence is missing, the system executes **Grounded Abstention** ("Insufficient Evidence").
- Reviewer records decision with justification; audit event is immutably appended.
