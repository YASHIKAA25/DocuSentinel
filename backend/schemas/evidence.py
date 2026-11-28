from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class EvidenceCandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    control_id: UUID
    control_code: Optional[str] = None
    control_title: Optional[str] = None
    document_id: UUID
    document_title: Optional[str] = None
    version_id: UUID
    chunk_id: UUID
    page_number: Optional[int] = None
    section_heading: Optional[str] = None
    excerpt: Optional[str] = None
    confidence_level: str  # High, Medium, Low
    provisional_score: float
    match_explanation: str
    status: str  # Suggested, Submitted, Approved, Rejected
    created_at: datetime


class EvidenceMappingCreate(BaseModel):
    control_id: UUID
    document_id: UUID
    version_id: UUID
    chunk_id: UUID


class EvidenceMappingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    control_id: UUID
    document_id: UUID
    version_id: UUID
    chunk_id: UUID
    status: str
    submitted_by_id: UUID
    created_at: datetime
    updated_at: datetime


class EvidenceReviewRequest(BaseModel):
    decision: str = Field(description="Approved, Rejected, or Escalated")
    justification_comment: str = Field(min_length=5, max_length=4000, description="Mandatory written review justification")


class EvidenceReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    evidence_mapping_id: UUID
    reviewer_id: UUID
    reviewer_email: str
    decision: str
    justification_comment: str
    reviewed_at: datetime
