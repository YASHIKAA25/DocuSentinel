import logging
import secrets
from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.security import Principal
from models.auth import Organization, OrganizationMembership, User, Workspace, WorkspaceMembership

logger = logging.getLogger(__name__)


class OrgService:
    """Manages organizations, workspaces, ownership transfer, and member invitations."""

    @classmethod
    def create_workspace(
        cls, db: Session, organization_id: UUID, name: str, description: Optional[str], principal: Principal
    ) -> Workspace:
        slug = name.lower().replace(" ", "-")[:50] + f"-{secrets.token_hex(2)}"
        ws = Workspace(
            organization_id=organization_id,
            name=name,
            slug=slug,
            description=description,
        )
        db.add(ws)
        db.flush()

        # Add creator as OWNER of this workspace
        db.add(WorkspaceMembership(workspace_id=ws.id, user_id=UUID(principal.user_id), role="OWNER"))
        db.commit()
        db.refresh(ws)
        return ws

    @classmethod
    def transfer_primary_ownership(
        cls, db: Session, organization_id: UUID, new_owner_id: UUID, principal: Principal
    ) -> Organization:
        org = db.query(Organization).filter(Organization.id == organization_id).first()
        if not org:
            raise HTTPException(status_code=404, detail="Organization not found")

        # Verify caller is the current primary owner
        if str(org.primary_owner_id) != str(principal.user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the current primary organization owner can transfer ownership.",
            )

        new_owner = db.query(User).filter(User.id == new_owner_id).first()
        if not new_owner:
            raise HTTPException(status_code=404, detail="Target user not found.")

        org.primary_owner_id = new_owner_id

        # Update memberships
        new_mem = db.query(OrganizationMembership).filter(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == new_owner_id,
        ).first()
        if new_mem:
            new_mem.role = "OWNER"

        old_mem = db.query(OrganizationMembership).filter(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == UUID(principal.user_id),
        ).first()
        if old_mem:
            old_mem.role = "ADMIN"

        db.commit()
        db.refresh(org)
        return org
