from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

try:
    import email_validator  # noqa: F401
    from pydantic import EmailStr
except ImportError:
    EmailStr = str  # type: ignore[misc,assignment]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: Optional[str] = None
    organization_name: str = Field(min_length=2, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    tenant_id: Optional[str] = "demo-tenant"
    organization_id: Optional[UUID] = None
    workspace_id: Optional[UUID] = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: Optional[str] = None
    role: str
    organization_id: Optional[UUID] = None
    workspace_id: Optional[UUID] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict


class SwitchWorkspaceRequest(BaseModel):
    workspace_id: UUID


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    slug: Optional[str] = None


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    primary_owner_id: UUID
    created_at: datetime


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    slug: Optional[str] = None
    description: Optional[str] = None


class WorkspaceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    name: str
    slug: str
    description: Optional[str] = None
    created_at: datetime


class MemberInviteRequest(BaseModel):
    email: EmailStr
    role: str = Field(default="CONTRIBUTOR")  # ADMIN, COMPLIANCE_MANAGER, CONTRIBUTOR, REVIEWER, VIEWER


class MemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    email: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime
