from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import Principal, get_principal, require_role
from core.tenant import tenant_scope
from models.control import Control
from models.document import Document, DocumentChunk
from models.evidence import EvidenceCandidate, EvidenceMapping, EvidenceReview
from schemas.evidence import (
    EvidenceCandidateResponse,
    EvidenceMappingCreate,
    EvidenceMappingResponse,
    EvidenceReviewRequest,
    EvidenceReviewResponse,
)
from services.evidence_service import EvidenceService

router = APIRouter(prefix="/evidence", tags=["Evidence Intelligence & Human Review"])


@router.post("/suggest", response_model=list[EvidenceCandidateResponse])
def generate_suggestions(
    control_id: Optional[UUID] = None,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "CONTRIBUTOR"])),
    db: Session = Depends(get_db),
):
    candidates = EvidenceService.generate_candidate_suggestions(db, principal, control_id)
    return candidates


@router.get("/candidates", response_model=list[EvidenceCandidateResponse])
def list_candidates(
    control_id: Optional[UUID] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    query = db.query(EvidenceCandidate).filter(tenant_scope(EvidenceCandidate, principal))
    if control_id:
        query = query.filter(EvidenceCandidate.control_id == control_id)
    if status_filter:
        query = query.filter(EvidenceCandidate.status == status_filter)
    candidates = query.order_by(EvidenceCandidate.created_at.desc()).all()

    # Enrich metadata
    results = []
    for c in candidates:
        ctrl = db.query(Control).filter(Control.id == c.control_id, tenant_scope(Control, principal)).first()
        doc = db.query(Document).filter(Document.id == c.document_id, tenant_scope(Document, principal)).first()
        chunk = db.query(DocumentChunk).filter(
            DocumentChunk.id == c.chunk_id,
            DocumentChunk.version_id == c.version_id,
            DocumentChunk.document_id == c.document_id,
        ).first()

        results.append(
            EvidenceCandidateResponse(
                id=c.id,
                control_id=c.control_id,
                control_code=ctrl.control_id if ctrl else "Unknown",
                control_title=ctrl.title if ctrl else "Control",
                document_id=c.document_id,
                document_title=doc.title if doc else "Document",
                version_id=c.version_id,
                chunk_id=c.chunk_id,
                page_number=chunk.page_number if chunk else None,
                section_heading=chunk.section_heading if chunk else None,
                excerpt=chunk.content[:400] if chunk else "",
                confidence_level=c.confidence_level,
                provisional_score=c.provisional_score,
                match_explanation=c.match_explanation,
                status=c.status,
                created_at=c.created_at,
            )
        )
    return results


@router.post("/mappings", response_model=EvidenceMappingResponse, status_code=status.HTTP_201_CREATED)
def submit_mapping(
    payload: EvidenceMappingCreate,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "CONTRIBUTOR"])),
    db: Session = Depends(get_db),
):
    mapping = EvidenceService.create_mapping(
        db=db,
        control_id=payload.control_id,
        document_id=payload.document_id,
        version_id=payload.version_id,
        chunk_id=payload.chunk_id,
        principal=principal,
    )
    return mapping


@router.get("/mappings", response_model=list[EvidenceMappingResponse])
def list_mappings(
    control_id: Optional[UUID] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    query = db.query(EvidenceMapping).filter(tenant_scope(EvidenceMapping, principal))
    if control_id:
        query = query.filter(EvidenceMapping.control_id == control_id)
    if status_filter:
        query = query.filter(EvidenceMapping.status == status_filter)
    return query.order_by(EvidenceMapping.created_at.desc()).all()


@router.patch("/reviews/{mapping_id}", response_model=EvidenceMappingResponse)
def review_evidence(
    mapping_id: UUID,
    payload: EvidenceReviewRequest,
    request: Request,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "REVIEWER"])),
    db: Session = Depends(get_db),
):
    correlation_id = request.headers.get("X-Request-ID")
    mapping = EvidenceService.review_evidence_mapping(
        db=db,
        mapping_id=mapping_id,
        decision=payload.decision,
        justification_comment=payload.justification_comment,
        principal=principal,
        correlation_id=correlation_id,
    )
    return mapping
