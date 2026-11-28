import uuid
from datetime import datetime
from typing import Any, Optional
from sqlalchemy.orm import Session

from core.security import Principal
from models.audit import AuditEvent


def record_audit_event(
    db: Session,
    principal: Principal,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    correlation_id: Optional[str] = None,
    outcome: str = "Success",
    ip_address: Optional[str] = None,
) -> AuditEvent:
    corr_id = correlation_id or str(uuid.uuid4())
    event = AuditEvent(
        tenant_id=principal.tenant_id,
        actor=principal.email,
        organization_id=principal.organization_id if principal.organization_id and principal.organization_id != "demo-org" else None,
        workspace_id=principal.workspace_id if principal.workspace_id and principal.workspace_id != "demo-workspace" else None,
        actor_id=str(principal.user_id),
        actor_email=principal.email,
        actor_role=principal.role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        correlation_id=corr_id,
        ip_address=ip_address,
        details=details or {},
    )
    db.add(event)
    return event


# Backward-compatible wrapper
def record_audit(
    db: Session,
    principal: Principal,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    correlation_id: Optional[str] = None,
) -> AuditEvent:
    return record_audit_event(
        db=db,
        principal=principal,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        correlation_id=correlation_id,
    )
