from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import Principal, get_principal, require_role
from core.tenant import tenant_scope
from models.audit import AuditEvent
from schemas.audit import AuditResponse

router = APIRouter(prefix="/audit", tags=["Immutable Audit Trail"])


@router.get("", response_model=list[AuditResponse])
def list_audit_events(
    action: Optional[str] = None,
    actor: Optional[str] = None,
    resource_type: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    limit: Optional[int] = Query(default=None, ge=1, le=200),
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "REVIEWER"])),
    db: Session = Depends(get_db),
):
    query = db.query(AuditEvent).filter(tenant_scope(AuditEvent, principal))
    if action:
        query = query.filter(AuditEvent.action.ilike(f"%{action}%"))
    if actor:
        query = query.filter(AuditEvent.actor_email.ilike(f"%{actor}%"))
    if resource_type:
        query = query.filter(AuditEvent.resource_type == resource_type)

    effective_limit = limit or page_size
    events = query.order_by(AuditEvent.created_at.desc()).offset((page - 1) * effective_limit).limit(effective_limit).all()

    return [
        AuditResponse(
            id=e.id,
            actor=e.actor_email,
            action=e.action,
            resource_type=e.resource_type,
            resource_id=e.resource_id,
            outcome=e.outcome,
            details=e.details or {},
            correlation_id=e.correlation_id,
            created_at=e.created_at,
        )
        for e in events
    ]
