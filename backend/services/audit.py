from uuid import uuid4

from sqlalchemy.orm import Session

from models.document import AuditEvent
from core.security import Principal


def record_audit(
    db: Session,
    principal: Principal,
    action: str,
    resource_type: str,
    resource_id: str | None,
    details: dict,
    correlation_id: str | None = None,
    outcome: str = "Success",
) -> AuditEvent:
    event = AuditEvent(
        tenant_id=principal.tenant_id,
        actor=principal.email,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        details=details,
        correlation_id=correlation_id or str(uuid4()),
    )
    db.add(event)
    return event
