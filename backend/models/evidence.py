import uuid
from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from core.database import Base


class EvidenceCandidate(Base):
    __tablename__ = "evidence_candidates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    workspace_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    control_id = Column(UUID(as_uuid=True), ForeignKey("controls.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    version_id = Column(UUID(as_uuid=True), nullable=False)
    chunk_id = Column(UUID(as_uuid=True), nullable=False)
    confidence_level = Column(String(20), nullable=False, default="Medium")  # High, Medium, Low
    provisional_score = Column(Float, nullable=False, default=0.5)
    match_explanation = Column(Text, nullable=False)
    status = Column(String(50), default="Suggested", index=True)  # Suggested, Submitted, Approved, Rejected
    created_by_ai = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class EvidenceMapping(Base):
    __tablename__ = "evidence_mappings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    workspace_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    control_id = Column(UUID(as_uuid=True), ForeignKey("controls.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    version_id = Column(UUID(as_uuid=True), nullable=False)
    chunk_id = Column(UUID(as_uuid=True), nullable=False)
    status = Column(String(50), default="Pending Review", index=True)  # Draft, Pending Review, Approved, Rejected
    submitted_by_id = Column(UUID(as_uuid=True), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class EvidenceReview(Base):
    __tablename__ = "evidence_reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    workspace_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    evidence_mapping_id = Column(UUID(as_uuid=True), ForeignKey("evidence_mappings.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(UUID(as_uuid=True), nullable=False)
    reviewer_email = Column(String(255), nullable=False)
    decision = Column(String(50), nullable=False)  # Approved, Rejected, Changes Requested
    justification_comment = Column(Text, nullable=False)  # Mandatory written review justification
    reviewed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
