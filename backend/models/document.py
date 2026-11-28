import uuid
from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID

try:
    from pgvector.sqlalchemy import Vector
except ImportError:
    from sqlalchemy.types import UserDefinedType

    class Vector(UserDefinedType):
        def __init__(self, dim=1536):
            self.dim = dim

        def get_col_spec(self, **kw):
            return f"vector({self.dim})"

from core.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    workspace_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    tenant_id = Column(String(100), index=True, nullable=True)  # Legacy / Tenant mapping
    title = Column(String(255), nullable=False)
    document_type = Column(String(100), index=True, default="Contract")  # Contract, Policy, SOP, Financial, Unclassified
    status = Column(String(50), default="Uploaded", index=True)  # Uploaded, Validating, Parsing, OCR, Chunking, Embedding, Indexing, Ready, Failed, Needs Review
    metadata_json = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)
    sha256_checksum = Column(String(64), nullable=True)
    metadata_json = Column(JSONB, default=dict)
    parsed_content = Column(JSONB, default=dict)  # {"page_count": N, "blocks": [...], "plain_text": "..."}
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version_id = Column(UUID(as_uuid=True), ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    organization_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    workspace_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    tenant_id = Column(String(100), index=True, nullable=True)
    chunk_index = Column(Integer, default=0)
    page_number = Column(Integer, nullable=True)  # Physical PDF page (1-based) or null
    section_heading = Column(String(255), nullable=True)  # Section heading or DOCX heading path
    structural_location = Column(String(255), nullable=True)  # e.g., "Heading 1 > Section 2 > Para 4"
    content = Column(Text, nullable=False)
    content_vector = Column(Vector(1536), nullable=True)  # 1536-dim dense vector
    search_vector = Column(TSVECTOR, nullable=True)  # PostgreSQL full-text search vector
    tokens = Column(Integer, default=0)
    block_type = Column(String(50), default="paragraph")
    metadata_json = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class DocumentProcessingJob(Base):
    __tablename__ = "document_processing_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    workspace_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    tenant_id = Column(String(100), nullable=True, index=True)
    document_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    version_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    status = Column(String(50), default="Queued", index=True)  # Queued, Running, Completed, Failed, Needs Review
    stage = Column(String(50), default="Validating")  # Validating, Parsing, OCR, Chunking, Embedding, Done
    error_message = Column(Text, nullable=True)
    attempts = Column(Integer, default=0)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


# Legacy alias for backward compatibility with initial ingestion scripts
IngestionJob = DocumentProcessingJob


# Legacy models retained for existing migrations / references
class ComplianceFinding(Base):
    __tablename__ = "compliance_findings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version_id = Column(UUID(as_uuid=True), ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False)
    document_id = Column(UUID(as_uuid=True), index=True, nullable=True)
    policy_id = Column(String(100), index=True)
    severity = Column(String(50))  # Critical, High, Medium, Low
    finding_summary = Column(Text)
    evidence_text = Column(Text)
    confidence_score = Column(Float, default=0.5)
    status = Column(String(50), default="Needs Review", index=True)
    policy_name = Column(String(255), nullable=True)
    page_number = Column(Integer, nullable=True)
    section_heading = Column(String(255), nullable=True)
    recommended_action = Column(Text, nullable=True)
    metadata_json = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Policy(Base):
    __tablename__ = "policies"

    id = Column(String(100), primary_key=True)
    tenant_id = Column(String(100), index=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    rule_type = Column(String(100), nullable=False)
    definition = Column(JSONB, nullable=False, default=dict)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Review(Base):
    __tablename__ = "reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(String(100), index=True, nullable=False)
    finding_id = Column(UUID(as_uuid=True), ForeignKey("compliance_findings.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_email = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
