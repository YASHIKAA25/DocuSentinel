from datetime import datetime
from typing import Any, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class FrameworkCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: Optional[str] = None
    version: str = "2022"


class FrameworkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: Optional[str] = None
    version: str
    active: bool
    created_at: datetime


class ControlCreate(BaseModel):
    framework_id: UUID
    control_id: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=5)
    category: Optional[str] = None
    domain: Optional[str] = None
    guidance: Optional[str] = None


class ControlResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    framework_id: UUID
    control_id: str
    title: str
    description: str
    category: Optional[str] = None
    domain: Optional[str] = None
    guidance: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class CSVImportResponse(BaseModel):
    framework_id: UUID
    imported_count: int
    errors: list[str] = []
