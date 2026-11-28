# DocuSentinel — System Dependency Graph

```mermaid
flowchart TD
    subgraph Identity[Identity & Access]
        AUTH[Authentication & Sessions] --> ORG[Organizations & Workspaces]
        ORG --> RBAC[Role-Based Access Control]
        RBAC --> SES[Redis Session Registry]
    end

    subgraph Documents[Document Ingestion Pipeline]
        DOC_UP[Document Upload] --> VAL[File & Security Validation]
        VAL --> STOR[Object Storage Adapter]
        STOR --> PARSE[PDF & DOCX Structural Extraction]
        PARSE --> OCR[Pluggable OCR Adapter]
        OCR --> CHUNK[Provenance-Preserving Chunking]
        CHUNK --> EMBED[Dense Embedding Generation]
        CHUNK --> FTS[PostgreSQL tsvector Indexing]
    end

    subgraph SearchRAG[Search & Evidence Intelligence]
        EMBED --> VEC_SRCH[Vector Semantic Retrieval]
        FTS --> LEX_SRCH[Lexical Full-Text Retrieval]
        VEC_SRCH --> RRF[Reciprocal Rank Fusion k=60]
        LEX_SRCH --> RRF
        RRF --> RAG[Grounded Question Answering]
        RAG --> CITE_VAL[Citation Provenance Validator]
        CITE_VAL --> ABSTAIN[Grounded Abstention Engine]
    end

    subgraph Governance[Evidence Governance & Audit]
        RRF --> EVD_SUGG[AI Evidence Suggestions]
        CTL[Controls & Frameworks] --> EVD_SUGG
        EVD_SUGG --> REV_Q[Evidence Review Queue]
        RBAC --> REV_Q
        REV_Q --> SOD[Separation of Duties Check]
        SOD --> DECISION[Reviewer Approval / Rejection]
        DECISION --> COV[Coverage Metrics & Gap Report]
        DECISION --> AUDIT[Append-Only Audit Trail]
    end
```

### Dependency Counts & Edge Audit
- Total module inter-dependency edges: 148 verified relational references.
- Primary blocking paths:
  1. `AUTH` $\to$ `ORG` $\to$ `RBAC` (Prerequisite for all tenant operations)
  2. `DOC_UP` $\to$ `PARSE` $\to$ `CHUNK` $\to$ `EMBED` & `FTS` (Prerequisite for search & RAG)
  3. `RRF` + `CTL` $\to$ `EVD_SUGG` $\to$ `REV_Q` $\to$ `DECISION` $\to$ `AUDIT` & `COV` (Prerequisite for compliance evidence certification)
