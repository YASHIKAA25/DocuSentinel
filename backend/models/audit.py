import uuid
from datetime import datetime
from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from core.database import Base


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Legacy fields kept populated to write safely into older local databases.
    tenant_id = Column(String(100), nullable=False, default="demo-tenant", index=True)
    actor = Column(String(255), nullable=False, default="system")
    organization_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    workspace_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    actor_id = Column(String(255), nullable=False, index=True)
    actor_email = Column(String(255), nullable=False)
    actor_role = Column(String(50), nullable=False)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(100), nullable=False, index=True)
    resource_id = Column(String(255), nullable=True)
    outcome = Column(String(50), nullable=False, default="Success")  # Success, Failure, Denied
    correlation_id = Column(String(100), nullable=False, index=True)
    ip_address = Column(String(50), nullable=True)
    details = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
