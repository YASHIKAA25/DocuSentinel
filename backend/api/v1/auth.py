import logging
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.config import get_settings
from core.security import Principal, get_principal, require_role
from schemas.auth import (
    LoginRequest,
    RegisterRequest,
    SwitchWorkspaceRequest,
    TokenResponse,
    UserResponse,
)
from services.auth_service import AuthService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication & Sessions"])


def _secure_cookie() -> bool:
    return get_settings().environment.lower() != "development"


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    user, org, ws, session_id = AuthService.register_user(
        db=db,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        organization_name=payload.organization_name,
    )
    # Set secure HttpOnly session cookie
    response.set_cookie(
        key="docusentinel_session",
        value=session_id,
        httponly=True,
        samesite="lax",
        secure=_secure_cookie(),
        max_age=12 * 60 * 60,
    )
    return TokenResponse(
        access_token=session_id,
        expires_in=12 * 3600,
        user={
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "organization_id": str(org.id),
            "workspace_id": str(ws.id),
            "role": "OWNER",
        },
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    user, session_id, org_id, workspace_id = AuthService.login_user(
        db=db,
        email=payload.email,
        password=payload.password,
        ip_address=ip,
        user_agent=user_agent,
    )

    response.set_cookie(
        key="docusentinel_session",
        value=session_id,
        httponly=True,
        samesite="lax",
        secure=_secure_cookie(),
        max_age=12 * 60 * 60,
    )

    return TokenResponse(
        access_token=session_id,
        expires_in=12 * 3600,
        user={
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "organization_id": org_id,
            "workspace_id": workspace_id,
            "role": "ADMIN",
        },
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(response: Response, principal: Principal = Depends(get_principal)):
    if principal.session_id:
        AuthService.logout(principal.session_id)
    response.delete_cookie("docusentinel_session")
    return {"status": "logged_out", "message": "Session revoked across active devices."}


@router.get("/me")
def current_user(principal: Principal = Depends(get_principal)):
    return {
        "id": principal.user_id,
        "email": principal.email,
        "organization_id": principal.organization_id,
        "workspace_id": principal.workspace_id,
        "role": principal.role,
        "tenant_id": principal.tenant_id,
    }


@router.post("/switch-workspace")
def switch_workspace(
    payload: SwitchWorkspaceRequest,
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    if not principal.session_id:
        raise HTTPException(status_code=400, detail="Cannot switch workspace on stateless token.")
    updated = AuthService.switch_workspace(principal.session_id, payload.workspace_id, db)
    return {"status": "switched", "workspace_id": str(payload.workspace_id), "role": updated.get("role")}
