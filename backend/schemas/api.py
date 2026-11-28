from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ErrorResponse(BaseModel):
    request_id: str
    error: str
    detail: str


class LoginRequest(BaseModel):
    email: str
    password: str
    tenant_id: str = "demo-tenant"


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: dict[str, str]


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    document_type: str | None = None
    status: str
    tenant_id: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    latest_version: int | None = None


class UploadResponse(BaseModel):
    document: DocumentResponse
    version_id: UUID
    job_id: UUID | None = None
    status: str
    message: str


class Citation(BaseModel):
    chunk_id: UUID
    document_id: UUID
    document_title: str
    version: int
    page: int | None = None
    section: str | None = None
    excerpt: str
    score: float


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=8, ge=1, le=30)
    document_type: str | None = None
    tags: list[str] = Field(default_factory=list)


class SearchResult(BaseModel):
    citation: Citation
    keyword_score: float
    semantic_score: float
    fused_score: float
    match_reason: str


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    retrieval_mode: str = "hybrid"
    latency_ms: float


class AnalystRequest(SearchRequest):
    session_id: str | None = None


class AnalystResponse(BaseModel):
    answer: str
    confidence: float
    insufficient_evidence: bool
    citations: list[Citation]
    query: str
    model: str
    demo_mode: bool
    latency_ms: float
    request_id: str


class PolicyCreate(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{2,80}$")
    name: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10)
    rule_type: str
    definition: dict[str, Any] = Field(default_factory=dict)
    active: bool = True


class PolicyResponse(PolicyCreate):
    model_config = ConfigDict(from_attributes=True)

    tenant_id: str
    created_at: datetime


class FindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    policy_id: str
    policy_name: str | None = None
    document_id: UUID | None = None
    version_id: UUID
    severity: str
    finding_summary: str
    evidence_text: str
    confidence_score: float
    status: str
    page_number: int | None = None
    section_heading: str | None = None
    recommended_action: str | None = None
    created_at: datetime | None = None


class ReviewUpdate(BaseModel):
    status: Literal["Approved", "Rejected", "Escalated", "Changes Requested"]
    comment: str | None = Field(default=None, max_length=4000)


class CompareRequest(BaseModel):
    document_id: UUID
    from_version: int = Field(ge=1)
    to_version: int = Field(ge=1)


class ComparisonChange(BaseModel):
    change_type: Literal["Added", "Removed", "Modified"]
    topic: str
    before: str | None = None
    after: str | None = None
    explanation: str
    severity: str
    citations: list[Citation] = Field(default_factory=list)


class CompareResponse(BaseModel):
    document_id: UUID
    from_version: int
    to_version: int
    changes: list[ComparisonChange]
    summary: str
    demo_mode: bool


class AuditResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor: str
    action: str
    resource_type: str
    resource_id: str | None = None
    outcome: str
    details: dict[str, Any]
    correlation_id: str
    created_at: datetime


class IngestionStatusResponse(BaseModel):
    document_id: UUID
    version_id: UUID
    status: str
    blocks: int = 0
    chunks: int = 0
    error: str | None = None
