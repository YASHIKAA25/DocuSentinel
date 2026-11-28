from datetime import datetime
from typing import Any, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    document_type: Optional[str] = "Contract"
    status: str
    tenant_id: Optional[str] = None
    organization_id: Optional[UUID] = None
    workspace_id: Optional[UUID] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    latest_version: Optional[int] = None


class DocumentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    version_number: int
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    created_at: datetime


class DocumentChunkResponse(BaseModel):
    id: str
    version_number: Optional[int] = 1
    page_number: Optional[int] = None
    section_heading: Optional[str] = None
    structural_location: Optional[str] = None
    content: str
    tokens: int = 0
    block_type: str = "paragraph"


class UploadResponse(BaseModel):
    document: DocumentResponse
    version_id: UUID
    job_id: Optional[UUID] = None
    status: str
    message: str


class IngestionStatusResponse(BaseModel):
    document_id: UUID
    version_id: UUID
    status: str
    blocks: int = 0
    chunks: int = 0
    error: Optional[str] = None
