import logging
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.v1.router import api_v1_router
from core.config import get_settings
from core.database import get_db, initialize_database
from core.redis import RedisClient
from core.security import Principal, get_principal, require_role
from core.tenant import tenant_scope
from models.document import ComplianceFinding, Document, Review
from schemas.api import CompareRequest, CompareResponse, FindingResponse, ReviewUpdate
from services.comparison import compare_versions
from services.seed_service import seed_bootstrap_admin, seed_enterprise_data
from services.audit_service import record_audit_event

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("docusentinel.api")
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    with get_db_session() as db:
        if settings.environment.lower() == "development":
            seed_enterprise_data(db)
        else:
            seed_bootstrap_admin(db)
    yield


class get_db_session:
    def __enter__(self):
        self.db = next(get_db())
        return self.db

    def __exit__(self, *_):
        self.db.close()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="DocuSentinel Enterprise Compliance Evidence Intelligence API",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    request.state.request_id = request_id
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled request failure request_id=%s path=%s", request_id, request.url.path)
        response = JSONResponse(
            status_code=500,
            content={"request_id": request_id, "error": "internal_error", "detail": "An internal error occurred."},
        )
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - started) * 1000:.2f}"
    return response


# Mount Modular API v1
app.include_router(api_v1_router)


# Root & System Probes
@app.get("/")
def root():
    return {
        "service": "docusentinel-api",
        "version": app.version,
        "docs": "/docs",
        "health": "/health",
        "ready": "/ready",
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "api",
        "demo_mode": settings.runtime_demo_mode,
        "provider": settings.genai_provider,
        "bootstrap_configured": bool(settings.bootstrap_admin_email and settings.bootstrap_admin_password),
    }


@app.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    checks = {"postgres": False, "redis": False}
    try:
        db.execute(text("SELECT 1"))
        checks["postgres"] = True
    except Exception as exc:
        logger.warning("Postgres readiness failed: %s", exc)

    try:
        checks["redis"] = RedisClient.is_healthy()
    except Exception as exc:
        logger.warning("Redis readiness failed: %s", exc)

    ready = all(checks.values())
    return JSONResponse(
        status_code=200 if ready else 503,
        content={"status": "ready" if ready else "not_ready", "checks": checks},
    )


# -------------------------------------------------------------
# Backward-compatible routes for compliance findings and compare
# -------------------------------------------------------------
@app.get("/api/v1/findings", response_model=list[FindingResponse], tags=["Compliance Findings"])
def list_findings(
    severity: str | None = None,
    document_id: str | None = None,
    finding_status: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    query = db.query(ComplianceFinding).join(
        Document, Document.id == ComplianceFinding.document_id
    ).filter(tenant_scope(Document, principal))
    if severity:
        query = query.filter(ComplianceFinding.severity == severity)
    if finding_status:
        query = query.filter(ComplianceFinding.status == finding_status)
    return query.order_by(ComplianceFinding.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()


@app.patch("/api/v1/findings/{finding_id}/review", response_model=FindingResponse, tags=["Compliance Findings"])
def review_finding(
    finding_id: str,
    payload: ReviewUpdate,
    request: Request,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "REVIEWER"])),
    db: Session = Depends(get_db),
):
    finding = db.query(ComplianceFinding).join(
        Document, Document.id == ComplianceFinding.document_id
    ).filter(
        ComplianceFinding.id == finding_id, tenant_scope(Document, principal)
    ).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    if not payload.comment or len(payload.comment.strip()) < 5:
        raise HTTPException(status_code=400, detail="Written review justification (min 5 characters) is required.")
    finding.status = payload.status
    db.add(Review(
        tenant_id=principal.tenant_id,
        finding_id=finding.id,
        reviewer_email=principal.email,
        status=payload.status,
        comment=payload.comment.strip(),
    ))
    record_audit_event(
        db=db,
        principal=principal,
        action="Compliance finding reviewed",
        resource_type="compliance_finding",
        resource_id=str(finding.id),
        details={"status": payload.status, "comment": payload.comment.strip()},
    )
    db.commit()
    db.refresh(finding)
    return finding


@app.post("/api/v1/compare", response_model=CompareResponse, tags=["Version Comparison"])
def compare_documents(
    payload: CompareRequest,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    try:
        return compare_versions(db, payload.document_id, payload.from_version, payload.to_version, principal)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/v1/exports/findings.md", tags=["Reports"])
def export_findings(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    from services.report_service import ReportService
    md_content = ReportService.generate_markdown_report(db, principal)
    return Response(
        content=md_content,
        media_type="text/markdown",
        headers={"Content-Disposition": "attachment; filename=docusentinel-findings.md"},
    )
