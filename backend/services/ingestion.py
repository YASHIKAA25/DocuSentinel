import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from core.security import Principal
from models.document import ComplianceFinding, Document, DocumentChunk, DocumentVersion, IngestionJob, Policy
from services.audit_service import record_audit_event
from services.chunking import SemanticChunker
from services.compliance import ComplianceEngine
from services.embeddings import EmbeddingService
from services.parsing import DocumentParser
from services.storage import ObjectStorage

logger = logging.getLogger(__name__)


def process_version(db: Session, version_id: str, tenant_id: str, actor: str = "system") -> dict:
    version = db.query(DocumentVersion).filter(DocumentVersion.id == version_id).first()
    if not version:
        raise ValueError("Document version not found")
    document = db.query(Document).filter(Document.id == version.document_id).first()
    if not document:
        raise PermissionError("Document not found")

    job = db.query(IngestionJob).filter(IngestionJob.version_id == version.id).order_by(IngestionJob.created_at.desc()).first()
    if job:
        job.status = "Running"
        job.attempts += 1
    try:
        document.status = "Validating"
        db.commit()
        filename = str((version.metadata_json or {}).get("filename") or Path(version.file_path).name)
        mime_type = (version.metadata_json or {}).get("mime_type")
        with ObjectStorage().local_path(version.file_path) as local_path:
            parsed = DocumentParser.parse(local_path, filename, mime_type)
        document.status = "OCR" if parsed.requires_ocr else "Extracting"
        db.commit()

        if not parsed.blocks:
            document.status = "Needs Review"
            version.parsed_content = {"page_count": parsed.page_count, "blocks": [], "metadata": parsed.metadata}
            if job:
                job.status = "Needs Review"
                job.error_message = "No text was extracted. Configure an OCR provider for scanned/image documents."
            db.commit()
            return {"status": "Needs Review", "blocks": 0, "chunks": 0}

        chunks = SemanticChunker.chunk_document(parsed)
        document.status = "Chunking"
        db.commit()

        # Idempotency: a retry replaces this version's derived chunks instead of duplicating them.
        db.query(DocumentChunk).filter(DocumentChunk.version_id == version.id).delete(synchronize_session=False)
        document.status = "Embedding"
        db.commit()

        for idx, chunk in enumerate(chunks, start=1):
            db.add(
                DocumentChunk(
                    version_id=version.id,
                    document_id=document.id,
                    organization_id=document.organization_id,
                    workspace_id=document.workspace_id,
                    tenant_id=tenant_id,
                    chunk_index=idx,
                    page_number=chunk.page_number,
                    section_heading=chunk.section_heading,
                    structural_location=chunk.structural_location,
                    content=chunk.content,
                    content_vector=EmbeddingService.get_embedding(chunk.content),
                    tokens=chunk.tokens or max(1, len(chunk.content.split())),
                    block_type=chunk.block_type,
                    metadata_json=chunk.metadata,
                )
            )
        document.status = "Indexing"
        version.parsed_content = {
            "page_count": parsed.page_count,
            "blocks": [block.model_dump(mode="json") for block in parsed.blocks],
            "plain_text": parsed.plain_text,
            "metadata": parsed.metadata,
        }
        db.commit()

        # Policy & Finding evaluation
        policies = db.query(Policy).filter(Policy.active.is_(True)).all()
        evaluations = ComplianceEngine.evaluate_document(parsed.plain_text, policies) if policies else []
        db.query(ComplianceFinding).filter(ComplianceFinding.version_id == version.id).delete(synchronize_session=False)
        for evaluation in evaluations:
            source = next((chunk for chunk in chunks if evaluation.evidence_text[:80].lower() in chunk.content.lower()), None)
            db.add(
                ComplianceFinding(
                    version_id=version.id,
                    document_id=document.id,
                    policy_id=evaluation.policy_id,
                    policy_name=evaluation.policy_name,
                    severity=evaluation.severity,
                    finding_summary=evaluation.finding_summary,
                    evidence_text=evaluation.evidence_text,
                    confidence_score=evaluation.confidence_score,
                    page_number=source.page_number if source else None,
                    section_heading=source.section_heading if source else None,
                    recommended_action=evaluation.recommended_action,
                    metadata_json={"deterministic": True, "source_block": source.metadata if source else {}},
                )
            )
        document.status = "Ready"
        document.updated_at = datetime.utcnow()
        if job:
            job.status = "Completed"
            job.completed_at = datetime.utcnow()

        principal = Principal(
            user_id="system",
            email=actor,
            organization_id=str(document.organization_id or tenant_id),
            workspace_id=str(document.workspace_id or "default-ws"),
            role="ADMIN",
        )
        record_audit_event(
            db=db,
            principal=principal,
            action="Document processed and indexed",
            resource_type="document_version",
            resource_id=str(version.id),
            details={"blocks": len(parsed.blocks), "chunks": len(chunks), "findings": len(evaluations)},
        )
        db.commit()
        return {"status": "Ready", "blocks": len(parsed.blocks), "chunks": len(chunks), "findings": len(evaluations)}
    except Exception as exc:
        db.rollback()
        document = db.query(Document).filter(Document.id == version.document_id).first()
        if document:
            document.status = "Failed"
        if job:
            job = db.query(IngestionJob).filter(IngestionJob.id == job.id).first()
            if job:
                job.status = "Failed"
                job.error_message = str(exc)[:2000]
        db.commit()
        logger.exception("Document ingestion failed for %s", version_id)
        raise
