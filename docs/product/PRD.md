# DocuSentinel — Product Requirements Document (PRD)

## 1. Product Summary
DocuSentinel is an AI-powered compliance evidence intelligence platform for B2B SaaS businesses (approx. 20–200 employees) preparing for or maintaining ISO 27001:2022 or SOC 2 Type II compliance.

## 2. Core Value Proposition
Compliance and legal teams spend hundreds of hours manually searching through vendor contracts, internal policies, and operational documents to verify security controls and satisfy audit inquiries.
DocuSentinel provides:
1. **Unified Compliance Document Repository**: Structured storage with physical page provenance for PDFs and structural section coordinates for DOCX.
2. **Hybrid Evidence Retrieval**: Dense vector embeddings (`pgvector`) combined with full-text lexical search (`tsvector` + GIN) fused via Reciprocal Rank Fusion (RRF, $k=60$).
3. **Grounded Question Answering (RAG)**: Natural language queries answered strictly using retrieved source chunks with validated citations.
4. **AI Evidence-to-Control Suggestions**: Automated matching of document excerpts to compliance controls with confidence scoring.
5. **Human-in-the-Loop Review**: Mandatory human approval/rejection with written justification and strict separation of duties (contributors cannot approve their own submissions).
6. **Immutable Audit Trail**: Append-only audit events tracking every search, document upload, AI analysis, and compliance review.

## 3. Product Principles
- **Defensible Answers**: Every claim must link directly to an exact document excerpt, version, and page or structural heading.
- **Zero Silent Approvals**: AI suggestions remain provisional until an authorized reviewer explicitly approves them with justification.
- **Strict Multi-Tenancy**: Complete tenant and workspace isolation at application and database query levels.
- **Copyright Boundary**: Do not bundle proprietary ISO or AICPA standards text; users import controls via CSV or create them manually.

## 4. User Personas
- **Chief Information Security Officer (CISO) / Owner**: Oversees compliance readiness, workspace creation, and final audit sign-offs.
- **Compliance Manager / Lead**: Manages frameworks, controls, and assigns review tasks.
- **Security Engineer / Contributor**: Uploads policies, contracts, architecture diagrams, and maps evidence candidates.
- **Compliance Reviewer**: Reviews evidence mappings, verifies excerpts against source files, and approves/rejects with audit justification.
- **Auditor / Viewer**: Read-only access to controls, approved evidence, coverage reports, and audit logs.
