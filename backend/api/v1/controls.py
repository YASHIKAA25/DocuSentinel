import csv
import io
import logging
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import Principal, get_principal, require_role
from core.tenant import tenant_scope
from models.control import Control, Framework
from schemas.control import (
    CSVImportResponse,
    ControlCreate,
    ControlResponse,
    FrameworkCreate,
    FrameworkResponse,
)
from services.audit_service import record_audit_event

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Compliance Frameworks & Controls"])


@router.get("/frameworks", response_model=list[FrameworkResponse])
def list_frameworks(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return db.query(Framework).filter(tenant_scope(Framework, principal)).all()


@router.post("/frameworks", response_model=FrameworkResponse, status_code=status.HTTP_201_CREATED)
def create_framework(
    payload: FrameworkCreate,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER"])),
    db: Session = Depends(get_db),
):
    fw = Framework(
        organization_id=UUID(principal.organization_id) if principal.organization_id != "demo-org" else db.query(Framework).first().organization_id,
        workspace_id=UUID(principal.workspace_id) if principal.workspace_id != "demo-workspace" else db.query(Framework).first().workspace_id,
        name=payload.name,
        description=payload.description,
        version=payload.version,
    )
    db.add(fw)
    record_audit_event(
        db=db,
        principal=principal,
        action="Compliance framework created",
        resource_type="framework",
        resource_id=str(fw.id),
        details={"name": fw.name},
    )
    db.commit()
    db.refresh(fw)
    return fw


@router.get("/controls", response_model=list[ControlResponse])
def list_controls(
    framework_id: Optional[UUID] = None,
    domain: Optional[str] = None,
    category: Optional[str] = None,
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    query = db.query(Control).filter(tenant_scope(Control, principal))
    if framework_id:
        query = query.filter(Control.framework_id == framework_id)
    if domain:
        query = query.filter(Control.domain == domain)
    if category:
        query = query.filter(Control.category == category)
    return query.order_by(Control.control_id).all()


@router.post("/controls", response_model=ControlResponse, status_code=status.HTTP_201_CREATED)
def create_control(
    payload: ControlCreate,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER"])),
    db: Session = Depends(get_db),
):
    fw = db.query(Framework).filter(
        Framework.id == payload.framework_id, tenant_scope(Framework, principal)
    ).first()
    if not fw:
        raise HTTPException(status_code=404, detail="Framework not found")

    ctrl = Control(
        framework_id=fw.id,
        organization_id=fw.organization_id,
        workspace_id=fw.workspace_id,
        control_id=payload.control_id,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        domain=payload.domain,
        guidance=payload.guidance,
    )
    db.add(ctrl)
    record_audit_event(
        db=db,
        principal=principal,
        action="Compliance control created",
        resource_type="control",
        resource_id=ctrl.control_id,
        details={"title": ctrl.title},
    )
    db.commit()
    db.refresh(ctrl)
    return ctrl


@router.post("/controls/import-csv", response_model=CSVImportResponse)
async def import_controls_csv(
    framework_id: UUID,
    file: UploadFile = File(...),
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER"])),
    db: Session = Depends(get_db),
):
    fw = db.query(Framework).filter(
        Framework.id == framework_id, tenant_scope(Framework, principal)
    ).first()
    if not fw:
        raise HTTPException(status_code=404, detail="Target framework not found")

    content = await file.read()
    text = content.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    imported = 0
    errors = []

    for row_num, row in enumerate(reader, start=2):
        cid = row.get("control_id") or row.get("id") or row.get("code")
        title = row.get("title") or row.get("name")
        desc = row.get("description") or row.get("desc")

        if not cid or not title or not desc:
            errors.append(f"Row {row_num}: Missing required field (control_id, title, description).")
            continue

        existing = db.query(Control).filter(Control.framework_id == fw.id, Control.control_id == cid).first()
        if existing:
            existing.title = title
            existing.description = desc
            existing.category = row.get("category", existing.category)
            existing.domain = row.get("domain", existing.domain)
        else:
            db.add(
                Control(
                    framework_id=fw.id,
                    organization_id=fw.organization_id,
                    workspace_id=fw.workspace_id,
                    control_id=cid.strip(),
                    title=title.strip(),
                    description=desc.strip(),
                    category=row.get("category"),
                    domain=row.get("domain"),
                )
            )
            imported += 1

    record_audit_event(
        db=db,
        principal=principal,
        action="Controls imported from CSV",
        resource_type="framework",
        resource_id=str(framework_id),
        details={"imported_count": imported, "error_count": len(errors)},
    )
    db.commit()
    return CSVImportResponse(framework_id=framework_id, imported_count=imported, errors=errors)
