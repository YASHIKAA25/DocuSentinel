from fastapi import APIRouter

from api.v1.audit import router as audit_router
from api.v1.auth import router as auth_router
from api.v1.controls import router as controls_router
from api.v1.documents import router as documents_router
from api.v1.evidence import router as evidence_router
from api.v1.orgs import router as orgs_router
from api.v1.rag import router as rag_router
from api.v1.reports import router as reports_router
from api.v1.search import router as search_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth_router)
api_v1_router.include_router(orgs_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(controls_router)
api_v1_router.include_router(search_router)
api_v1_router.include_router(rag_router)
api_v1_router.include_router(evidence_router)
api_v1_router.include_router(reports_router)
api_v1_router.include_router(audit_router)

__all__ = ["api_v1_router"]
