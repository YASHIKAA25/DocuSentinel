import logging
from pathlib import Path
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy.orm import Session

from core.config import get_settings
from core.database import get_db
from core.security import Principal, get_principal, require_role
from core.tenant import tenant_scope
from models.document import Document, DocumentChunk, DocumentProcessingJob, DocumentVersion
from schemas.document import (
    DocumentChunkResponse,
    DocumentResponse,
    DocumentVersionResponse,
    IngestionStatusResponse,
    UploadResponse,
)
from services.audit_service import record_audit_event
from services.ingestion import process_version
from services.storage import ObjectStorage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["Document Lifecycle & Ingestion"])
storage = ObjectStorage()


def _to_doc_response(doc: Document, db: Session) -> DocumentResponse:
    latest = (
        db.query(DocumentVersion)
        .filter(DocumentVersion.document_id == doc.id)
        .order_by(DocumentVersion.version_number.desc())
        .first()
    )
    return DocumentResponse(
        id=doc.id,
        title=doc.title,
        document_type=doc.document_type,
        status=doc.status,
        tenant_id=doc.tenant_id,
        organization_id=doc.organization_id,
        workspace_id=doc.workspace_id,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        latest_version=latest.version_number if latest else 1,
    )


@router.post("", response_model=UploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    document_type: str = Form(default="Contract"),
    document_id: Optional[UUID] = Form(default=None),
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "CONTRIBUTOR"])),
    db: Session = Depends(get_db),
    request: Request = None,
):
    settings = get_settings()
    doc = None
    if document_id:
        doc = db.query(Document).filter(
            Document.id == document_id, tenant_scope(Document, principal)
        ).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

    path, metadata = await storage.save_upload(file, principal.tenant_id)

    if not doc:
        doc = Document(
            organization_id=UUID(principal.organization_id) if principal.organization_id != "demo-org" else None,
            workspace_id=UUID(principal.workspace_id) if principal.workspace_id != "demo-workspace" else None,
            tenant_id=principal.tenant_id,
            title=title or metadata["filename"],
            document_type=document_type,
            status="Uploaded",
        )
        db.add(doc)
        db.flush()

    latest = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc.id).order_by(DocumentVersion.version_number.desc()).first()
    version_num = (latest.version_number + 1) if latest else 1

    version = DocumentVersion(
        document_id=doc.id,
        version_number=version_num,
        file_path=path,
        file_size=metadata.get("size_bytes"),
        mime_type=metadata.get("mime_type"),
        sha256_checksum=metadata.get("checksum"),
        metadata_json={**metadata, "uploaded_by": principal.email},
    )
    db.add(version)
    db.flush()

    job = DocumentProcessingJob(
        organization_id=doc.organization_id,
        workspace_id=doc.workspace_id,
        tenant_id=principal.tenant_id,
        document_id=doc.id,
        version_id=version.id,
        status="Queued",
    )
    db.add(job)

    record_audit_event(
        db=db,
        principal=principal,
        action="Document uploaded",
        resource_type="document",
        resource_id=str(doc.id),
        details={"filename": metadata["filename"], "version": version.version_number},
    )
    db.commit()

    # Free web-only deployments have no background worker, so process inline.
    # Local and paid deployments can keep using the Celery worker.
    if settings.ingestion_mode.strip().lower() == "inline":
        try:
            process_version(db, version.id, principal.tenant_id, principal.email)
        except Exception as sync_exc:
            logger.exception("Synchronous ingestion failed: %s", sync_exc)
            job = db.get(DocumentProcessingJob, job.id) or job
            job.status = "Failed"
            job.error_message = str(sync_exc)[:2000]
            db.commit()
    else:
        try:
            from workers.ingestion import process_document_version
            process_document_version.delay(str(version.id), principal.tenant_id)
        except Exception as exc:
            logger.info("Celery queue dispatch fallback to synchronous processing: %s", exc)
            try:
                process_version(db, version.id, principal.tenant_id, principal.email)
            except Exception as sync_exc:
                logger.exception("Synchronous ingestion failed: %s", sync_exc)
                job = db.get(DocumentProcessingJob, job.id) or job
                job.status = "Failed"
                job.error_message = str(sync_exc)[:2000]
                db.commit()

    db.refresh(doc)
    db.refresh(job)
    return UploadResponse(
        document=_to_doc_response(doc, db),
        version_id=version.id,
        job_id=job.id,
        status=doc.status,
        message=f"Document accepted. Current status: {doc.status}.",
    )


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    document_type: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    query = db.query(Document).filter(tenant_scope(Document, principal))
    if status_filter:
        query = query.filter(Document.status == status_filter)
    if document_type:
        query = query.filter(Document.document_type == document_type)

    docs = query.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return [_to_doc_response(d, db) for d in docs]


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: UUID, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id, tenant_scope(Document, principal)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return _to_doc_response(doc, db)


@router.get("/{document_id}/chunks", response_model=list[DocumentChunkResponse])
def get_document_chunks(document_id: UUID, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id, tenant_scope(Document, principal)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    latest_ver = db.query(DocumentVersion).filter(DocumentVersion.document_id == document_id).order_by(DocumentVersion.version_number.desc()).first()
    if not latest_ver:
        return []

    chunks = db.query(DocumentChunk).filter(DocumentChunk.version_id == latest_ver.id).order_by(DocumentChunk.page_number, DocumentChunk.chunk_index).all()
    return [
        DocumentChunkResponse(
            id=str(c.id),
            version_number=latest_ver.version_number,
            page_number=c.page_number,
            section_heading=c.section_heading,
            structural_location=c.structural_location,
            content=c.content,
            tokens=c.tokens or 0,
            block_type=c.block_type or "paragraph",
        )
        for c in chunks
    ]


@router.post("/{document_id}/reprocess", response_model=IngestionStatusResponse)
def reprocess_document(
    document_id: UUID,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER"])),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, tenant_scope(Document, principal)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    latest_ver = db.query(DocumentVersion).filter(DocumentVersion.document_id == document_id).order_by(DocumentVersion.version_number.desc()).first()
    if not latest_ver:
        raise HTTPException(status_code=404, detail="No document version found to process")

    result = process_version(db, str(latest_ver.id), principal.tenant_id, principal.email)
    record_audit_event(
        db=db,
        principal=principal,
        action="Document reprocessed",
        resource_type="document",
        resource_id=str(doc.id),
        details={"blocks": result.get("blocks", 0), "chunks": result.get("chunks", 0)},
    )
    db.commit()
    return IngestionStatusResponse(
        document_id=doc.id,
        version_id=latest_ver.id,
        status=result["status"],
        blocks=result.get("blocks", 0),
        chunks=result.get("chunks", 0),
    )


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
def delete_document(
    document_id: UUID,
    principal: Principal = Depends(require_role(["OWNER", "ADMIN"])),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id, tenant_scope(Document, principal)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    title = doc.title
    # Cleanup physical files from storage
    versions = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc.id).all()
    for v in versions:
        if v.file_path:
            try:
                storage.delete(v.file_path)
            except Exception as exc:
                logger.warning("Could not delete stored file %s: %s", v.file_path, exc)

    db.delete(doc)
    record_audit_event(
        db=db,
        principal=principal,
        action="Document deleted",
        resource_type="document",
        resource_id=str(document_id),
        details={"title": title},
    )
    db.commit()
    return {"status": "deleted", "document_id": str(document_id), "title": title}
