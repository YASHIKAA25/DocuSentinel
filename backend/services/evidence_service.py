import logging
import uuid
from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.security import Principal
from core.tenant import tenant_scope
from models.control import Control
from models.document import Document, DocumentChunk, DocumentVersion
from models.evidence import EvidenceCandidate, EvidenceMapping, EvidenceReview
from services.audit_service import record_audit_event
from services.embeddings import EmbeddingService

logger = logging.getLogger(__name__)


class EvidenceService:
    """Manages AI evidence suggestions, candidate mappings, and human-in-the-loop review with separation of duties."""

    @classmethod
    def generate_candidate_suggestions(
        cls, db: Session, principal: Principal, control_id: Optional[UUID] = None
    ) -> list[EvidenceCandidate]:
        # 1. Fetch controls
        ctrl_query = db.query(Control)
        ctrl_query = ctrl_query.filter(tenant_scope(Control, principal))
        if control_id:
            ctrl_query = ctrl_query.filter(Control.id == control_id)
        controls = ctrl_query.all()

        # 2. Fetch ready document chunks
        chunk_query = (
            db.query(DocumentChunk, DocumentVersion, Document)
            .join(DocumentVersion, DocumentVersion.id == DocumentChunk.version_id)
            .join(Document, Document.id == DocumentVersion.document_id)
            .filter(Document.status == "Ready")
        )
        chunk_query = chunk_query.filter(tenant_scope(Document, principal))
        chunks = chunk_query.all()

        if not controls or not chunks:
            return []

        suggestions: list[EvidenceCandidate] = []
        for ctrl in controls:
            ctrl_vector = EmbeddingService.get_embedding(f"{ctrl.title} {ctrl.description}")
            best_chunk = None
            best_sim = 0.0

            for chunk, version, doc in chunks:
                sim = EmbeddingService.cosine_similarity(ctrl_vector, chunk.content_vector)
                if sim > best_sim:
                    best_sim = sim
                    best_chunk = (chunk, version, doc)

            if best_chunk and best_sim >= 0.25:
                chunk, version, doc = best_chunk
                conf = "High" if best_sim > 0.6 else "Medium" if best_sim > 0.4 else "Low"

                candidate = EvidenceCandidate(
                    organization_id=doc.organization_id or principal.organization_id,
                    workspace_id=doc.workspace_id or principal.workspace_id,
                    control_id=ctrl.id,
                    document_id=doc.id,
                    version_id=version.id,
                    chunk_id=chunk.id,
                    confidence_level=conf,
                    provisional_score=round(best_sim, 4),
                    match_explanation=f"Text excerpt directly matches '{ctrl.title}' security control intent.",
                    status="Suggested",
                    created_by_ai=True,
                )
                db.add(candidate)
                suggestions.append(candidate)

        db.commit()
        return suggestions

    @classmethod
    def create_mapping(
        cls,
        db: Session,
        control_id: UUID,
        document_id: UUID,
        version_id: UUID,
        chunk_id: UUID,
        principal: Principal,
    ) -> EvidenceMapping:
        control = db.query(Control).filter(
            Control.id == control_id, tenant_scope(Control, principal)
        ).first()
        document = db.query(Document).filter(
            Document.id == document_id, tenant_scope(Document, principal)
        ).first()
        version = db.query(DocumentVersion).filter(
            DocumentVersion.id == version_id, DocumentVersion.document_id == document_id
        ).first()
        chunk = db.query(DocumentChunk).filter(
            DocumentChunk.id == chunk_id,
            DocumentChunk.version_id == version_id,
            DocumentChunk.document_id == document_id,
        ).first()
        if not control or not document or not version or not chunk:
            raise HTTPException(status_code=404, detail="Evidence source or control not found")

        mapping = EvidenceMapping(
            organization_id=document.organization_id,
            workspace_id=document.workspace_id,
            control_id=control_id,
            document_id=document_id,
            version_id=version_id,
            chunk_id=chunk_id,
            status="Pending Review",
            submitted_by_id=principal.user_id,
        )
        db.add(mapping)
        db.flush()

        record_audit_event(
            db=db,
            principal=principal,
            action="Evidence submitted for review",
            resource_type="evidence_mapping",
            resource_id=str(mapping.id),
            details={"control_id": str(control_id), "document_id": str(document_id)},
        )
        db.commit()
        db.refresh(mapping)
        return mapping

    @classmethod
    def review_evidence_mapping(
        cls,
        db: Session,
        mapping_id: UUID,
        decision: str,  # Approved, Rejected, Escalated
        justification_comment: str,
        principal: Principal,
        correlation_id: Optional[str] = None,
    ) -> EvidenceMapping:
        mapping = db.query(EvidenceMapping).filter(
            EvidenceMapping.id == mapping_id, tenant_scope(EvidenceMapping, principal)
        ).first()
        if not mapping:
            raise HTTPException(status_code=404, detail="Evidence mapping not found")

        # 1. ENFORCE SEPARATION OF DUTIES: Submitter CANNOT approve their own evidence
        if str(mapping.submitted_by_id) == str(principal.user_id) and decision.lower() == "approved":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Separation of duties violation: A contributor cannot approve their own evidence submission.",
            )

        # 2. ENFORCE MANDATORY WRITTEN JUSTIFICATION
        if not justification_comment or len(justification_comment.strip()) < 5:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Written justification comment (min 5 characters) is mandatory for evidence review decisions.",
            )

        # 3. Update Mapping
        norm_decision = "Approved" if decision.lower() == "approved" else "Rejected"
        mapping.status = norm_decision

        review = EvidenceReview(
            organization_id=mapping.organization_id,
            workspace_id=mapping.workspace_id,
            evidence_mapping_id=mapping.id,
            reviewer_id=principal.user_id,
            reviewer_email=principal.email,
            decision=norm_decision,
            justification_comment=justification_comment.strip(),
        )
        db.add(review)

        # 4. Record Immutable Audit Event
        record_audit_event(
            db=db,
            principal=principal,
            action=f"Evidence {norm_decision.lower()}",
            resource_type="evidence_mapping",
            resource_id=str(mapping.id),
            correlation_id=correlation_id,
            details={
                "decision": norm_decision,
                "justification": justification_comment.strip(),
                "control_id": str(mapping.control_id),
                "document_id": str(mapping.document_id),
            },
        )
        db.commit()
        db.refresh(mapping)
        return mapping
