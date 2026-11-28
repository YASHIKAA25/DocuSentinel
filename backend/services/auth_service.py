import logging
import secrets
import uuid
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.redis import SessionRegistry
from core.security import Principal, hash_password, verify_password
from models.auth import Organization, OrganizationMembership, SessionRecord, User, Workspace, WorkspaceMembership

logger = logging.getLogger(__name__)


class AuthService:
    """Manages user registration, authentication, workspace session switching, and Redis session revocation."""

    @classmethod
    def register_user(
        cls,
        db: Session,
        email: str,
        password: str,
        full_name: Optional[str] = None,
        organization_name: str = "Acme Corp",
    ) -> tuple[User, Organization, Workspace, str]:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            raise HTTPException(status_code=400, detail="User with this email already exists.")

        # 1. Create User
        organization_id = uuid.uuid4()
        user = User(
            id=uuid.uuid4(),
            tenant_id=str(organization_id),
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role="OWNER",
            is_active=True,
        )
        db.add(user)
        db.flush()

        # 2. Create Organization with user as primary owner
        slug = organization_name.lower().replace(" ", "-")[:50] + f"-{secrets.token_hex(3)}"
        org = Organization(
            id=organization_id,
            name=organization_name,
            slug=slug,
            primary_owner_id=user.id,
        )
        db.add(org)
        db.flush()

        # 3. Create Default Workspace
        ws = Workspace(
            organization_id=org.id,
            name="Primary Workspace",
            slug="primary",
            description="Default compliance workspace",
        )
        db.add(ws)
        db.flush()

        # 4. Add Memberships
        db.add(OrganizationMembership(organization_id=org.id, user_id=user.id, role="OWNER"))
        db.add(WorkspaceMembership(workspace_id=ws.id, user_id=user.id, role="OWNER"))
        db.commit()

        # 5. Create Session in Redis
        session_id = secrets.token_urlsafe(32)
        SessionRegistry.create_session(
            session_id=session_id,
            user_id=str(user.id),
            email=user.email,
            organization_id=str(org.id),
            workspace_id=str(ws.id),
            role="OWNER",
        )

        return user, org, ws, session_id

    @classmethod
    def login_user(
        cls,
        db: Session,
        email: str,
        password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> tuple[User, str, str, str]:
        user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials. Please verify your email and password.",
            )

        # Find primary or first organization membership
        org_mem = db.query(OrganizationMembership).filter(OrganizationMembership.user_id == user.id).first()
        org_id = str(org_mem.organization_id) if org_mem else "demo-org"
        role = org_mem.role if org_mem else "ADMIN"

        # Find first workspace
        ws_mem = db.query(WorkspaceMembership).filter(WorkspaceMembership.user_id == user.id).first()
        workspace_id = str(ws_mem.workspace_id) if ws_mem else "demo-workspace"
        if ws_mem:
            role = ws_mem.role

        session_id = secrets.token_urlsafe(32)
        SessionRegistry.create_session(
            session_id=session_id,
            user_id=str(user.id),
            email=user.email,
            organization_id=org_id,
            workspace_id=workspace_id,
            role=role,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return user, session_id, org_id, workspace_id

    @classmethod
    def switch_workspace(cls, session_id: str, new_workspace_id: uuid.UUID, db: Session) -> dict:
        session_data = SessionRegistry.get_session(session_id)
        if not session_data:
            raise HTTPException(status_code=401, detail="Session expired or invalid.")

        user_id = session_data["user_id"]
        # Verify user has membership in the requested workspace
        mem = db.query(WorkspaceMembership).filter(
            WorkspaceMembership.workspace_id == new_workspace_id,
            WorkspaceMembership.user_id == uuid.UUID(user_id),
        ).first()

        if not mem:
            raise HTTPException(status_code=403, detail="Access denied. You are not a member of this workspace.")

        updated = SessionRegistry.update_workspace(session_id, str(new_workspace_id), mem.role)
        return updated or session_data

    @classmethod
    def logout(cls, session_id: str) -> None:
        SessionRegistry.revoke_session(session_id)
