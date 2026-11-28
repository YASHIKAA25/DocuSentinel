import hashlib
import hmac
import logging
import secrets
from dataclasses import dataclass
from typing import Optional

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from core.config import get_settings
from core.database import get_db

logger = logging.getLogger(__name__)

# Canonical tenant roles
ROLES = ["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "CONTRIBUTOR", "REVIEWER", "VIEWER"]

ROLE_PERMISSIONS = {
    "OWNER": {
        "org:delete", "org:transfer", "org:manage_billing", "workspace:create", "workspace:delete",
        "member:invite", "member:deactivate", "document:upload", "document:delete", "document:view",
        "control:create", "control:edit", "control:delete", "control:view",
        "evidence:submit", "evidence:review", "reports:view", "reports:export", "audit:view",
    },
    "ADMIN": {
        "workspace:create", "workspace:delete", "member:invite", "member:deactivate",
        "document:upload", "document:delete", "document:view",
        "control:create", "control:edit", "control:delete", "control:view",
        "evidence:submit", "evidence:review", "reports:view", "reports:export", "audit:view",
    },
    "COMPLIANCE_MANAGER": {
        "document:upload", "document:view", "control:create", "control:edit", "control:view",
        "evidence:submit", "evidence:review", "reports:view", "reports:export", "audit:view",
    },
    "CONTRIBUTOR": {
        "document:upload", "document:view", "control:view",
        "evidence:submit", "reports:view",
    },
    "REVIEWER": {
        "document:view", "control:view", "evidence:review", "reports:view", "reports:export", "audit:view",
    },
    "VIEWER": {
        "document:view", "control:view", "reports:view",
    },
}


@dataclass
class Principal:
    user_id: str
    email: str
    organization_id: str
    workspace_id: str
    role: str
    session_id: Optional[str] = None

    @property
    def tenant_id(self) -> str:
        return self.organization_id

    def has_permission(self, permission: str) -> bool:
        allowed = ROLE_PERMISSIONS.get(self.role, set())
        return permission in allowed


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}:{digest}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password or ":" not in hashed_password:
        return False
    salt, digest = hashed_password.split(":", 1)
    expected = hashlib.sha256(f"{salt}{plain_password}".encode()).hexdigest()
    return hmac.compare_digest(digest, expected)


def create_access_token(principal: Principal) -> str:
    # Deterministic compact token containing session reference
    return principal.session_id or secrets.token_urlsafe(32)


def get_principal(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    docusentinel_session: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db),
) -> Principal:
    settings = get_settings()

    # 1. Extract session token
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:].strip()
    elif docusentinel_session:
        token = docusentinel_session.strip()

    # 2. Redis Session Registry lookup
    if token:
        try:
            from core.redis import SessionRegistry
            session_data = SessionRegistry.get_session(token)
            if session_data:
                SessionRegistry.touch_session(token)
                return Principal(
                    user_id=session_data["user_id"],
                    email=session_data["email"],
                    organization_id=session_data.get("organization_id", "demo-org"),
                    workspace_id=session_data.get("workspace_id", "demo-workspace"),
                    role=session_data.get("role", "ADMIN"),
                    session_id=token,
                )
        except Exception as exc:
            logger.warning("Redis session check failed: %s", exc)
        # A supplied but expired/unknown session is an authentication failure.
        # Do not silently turn it into a development owner session; that made
        # stale browser tokens appear logged in while bypassing the login flow.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 3. Development / Demo Fallback
    # Missing LLM credentials can enable demo answers, but must never change
    # authentication behavior in staging or production.
    if settings.environment.lower() == "development":
        return Principal(
            user_id="dev-admin-id",
            email=settings.bootstrap_admin_email or "admin@docusentinel.local",
            organization_id="demo-org",
            workspace_id="demo-workspace",
            role="OWNER",
            session_id="dev-session-token",
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Please sign in.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_role(allowed_roles: list[str]):
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if principal.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Role '{principal.role}' is not authorized for this operation.",
            )
        return principal
    return dependency


def require_permission(permission: str):
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if not principal.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Missing required permission: {permission}",
            )
        return principal
    return dependency
