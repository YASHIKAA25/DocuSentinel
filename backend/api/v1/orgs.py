from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.redis import SessionRegistry
from core.security import Principal, get_principal, require_role
from models.auth import Organization, OrganizationMembership, User, Workspace, WorkspaceMembership
from schemas.auth import (
    MemberInviteRequest,
    MemberResponse,
    OrganizationCreate,
    OrganizationResponse,
    WorkspaceCreate,
    WorkspaceResponse,
)
from services.audit_service import record_audit_event
from services.org_service import OrgService

router = APIRouter(tags=["Organizations & Workspaces"])


@router.get("/organizations", response_model=list[OrganizationResponse])
def list_organizations(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    memberships = db.query(OrganizationMembership).filter(OrganizationMembership.user_id == UUID(principal.user_id)).all()
    org_ids = [m.organization_id for m in memberships]
    return db.query(Organization).filter(Organization.id.in_(org_ids)).all()


@router.post("/organizations/{organization_id}/transfer-owner", response_model=OrganizationResponse)
def transfer_owner(
    organization_id: UUID,
    new_owner_id: UUID,
    principal: Principal = Depends(require_role(["OWNER"])),
    db: Session = Depends(get_db),
):
    org = OrgService.transfer_primary_ownership(db, organization_id, new_owner_id, principal)
    record_audit_event(
        db=db,
        principal=principal,
        action="Organization ownership transferred",
        resource_type="organization",
        resource_id=str(organization_id),
        details={"new_owner_id": str(new_owner_id)},
    )
    db.commit()
    return org


@router.get("/workspaces", response_model=list[WorkspaceResponse])
def list_workspaces(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    if principal.organization_id == "demo-org":
        return []
    memberships = db.query(WorkspaceMembership).filter(WorkspaceMembership.user_id == UUID(principal.user_id)).all()
    ws_ids = [m.workspace_id for m in memberships]
    return db.query(Workspace).filter(
        Workspace.id.in_(ws_ids),
        Workspace.organization_id == UUID(principal.organization_id),
    ).all()


@router.post("/workspaces", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN"])),
    db: Session = Depends(get_db),
):
    org_id = UUID(principal.organization_id) if principal.organization_id != "demo-org" else db.query(Organization).first().id
    ws = OrgService.create_workspace(db, org_id, payload.name, payload.description, principal)
    record_audit_event(
        db=db,
        principal=principal,
        action="Workspace created",
        resource_type="workspace",
        resource_id=str(ws.id),
        details={"name": ws.name},
    )
    db.commit()
    return ws


@router.get("/members", response_model=list[MemberResponse])
def list_members(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    if principal.workspace_id == "demo-workspace":
        return []
    memberships = db.query(WorkspaceMembership).filter(
        WorkspaceMembership.workspace_id == UUID(principal.workspace_id)
    ).all()
    results = []
    for m in memberships:
        u = db.query(User).filter(User.id == m.user_id).first()
        results.append(
            MemberResponse(
                id=m.id,
                user_id=m.user_id,
                email=u.email if u else "user@example.com",
                role=m.role,
                is_active=u.is_active if u else True,
                created_at=m.created_at,
            )
        )
    return results


@router.post("/members/{user_id}/deactivate")
def deactivate_member(
    user_id: UUID,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN"])),
    db: Session = Depends(get_db),
):
    if principal.workspace_id == "demo-workspace":
        raise HTTPException(status_code=404, detail="Member not found")
    membership = db.query(WorkspaceMembership).filter(
        WorkspaceMembership.workspace_id == UUID(principal.workspace_id),
        WorkspaceMembership.user_id == user_id,
    ).first()
    if not membership:
        raise HTTPException(status_code=404, detail="Member not found")

    other_workspace = db.query(WorkspaceMembership).filter(
        WorkspaceMembership.user_id == user_id,
        WorkspaceMembership.workspace_id != UUID(principal.workspace_id),
    ).first()
    other_organization = db.query(OrganizationMembership).filter(
        OrganizationMembership.user_id == user_id,
        OrganizationMembership.organization_id != UUID(principal.organization_id),
    ).first()
    if other_workspace or other_organization:
        raise HTTPException(
            status_code=409,
            detail="This account has memberships outside the current workspace. Global account deactivation is not allowed here.",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False

    # Revoke all active Redis sessions immediately
    SessionRegistry.revoke_all_user_sessions(str(user.id))

    record_audit_event(
        db=db,
        principal=principal,
        action="Member deactivated and sessions revoked",
        resource_type="user",
        resource_id=str(user.id),
        details={"email": user.email},
    )
    db.commit()
    return {"status": "deactivated", "user_id": str(user_id)}
