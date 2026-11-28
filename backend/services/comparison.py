import difflib
import re
from uuid import UUID

from sqlalchemy.orm import Session

from core.security import Principal
from core.tenant import tenant_scope
from models.document import Document, DocumentChunk, DocumentVersion
from services.rag import _citation
from services.rag_types import RetrievedChunk


def compare_versions(db: Session, document_id: UUID, from_version: int, to_version: int, principal: Principal) -> dict:
    document = db.query(Document).filter(
        Document.id == document_id, tenant_scope(Document, principal)
    ).first()
    if not document:
        raise ValueError("Document not found")
    versions = db.query(DocumentVersion).filter(DocumentVersion.document_id == document_id, DocumentVersion.version_number.in_([from_version, to_version])).all()
    by_number = {version.version_number: version for version in versions}
    if from_version not in by_number or to_version not in by_number:
        raise ValueError("Both document versions are required for comparison")
    before = str((by_number[from_version].parsed_content or {}).get("plain_text", ""))
    after = str((by_number[to_version].parsed_content or {}).get("plain_text", ""))
    before_lines = [line.strip() for line in re.split(r"\n+", before) if line.strip()]
    after_lines = [line.strip() for line in re.split(r"\n+", after) if line.strip()]
    matcher = difflib.SequenceMatcher(a=before_lines, b=after_lines, autojunk=False)
    changes = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        before_text = "\n".join(before_lines[i1:i2]) or None
        after_text = "\n".join(after_lines[j1:j2]) or None
        subject = (after_text or before_text or "Unlabelled change")[:100]
        lowered = subject.lower()
        severity = "High" if any(term in lowered for term in ("termination", "liability", "indemnity", "payment")) else "Medium"
        change_type = "Modified" if tag == "replace" else "Added" if tag == "insert" else "Removed"
        related = db.query(DocumentChunk).filter(DocumentChunk.version_id.in_([by_number[from_version].id, by_number[to_version].id])).all()
        citations = []
        for chunk in related:
            if any(part and part[:60].lower() in chunk.content.lower() for part in (before_text, after_text)):
                version = by_number[from_version] if chunk.version_id == by_number[from_version].id else by_number[to_version]
                citations.append(_citation(RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=document.id,
                    document_title=document.title,
                    version=version.version_number,
                    page_number=chunk.page_number,
                    section_heading=chunk.section_heading,
                    content=chunk.content,
                    fused_score=0.5,
                )))
        changes.append({
            "change_type": change_type,
            "topic": subject,
            "before": before_text,
            "after": after_text,
            "explanation": f"{change_type} document language detected between versions {from_version} and {to_version}.",
            "severity": severity,
            "citations": citations[:4],
        })
    return {
        "document_id": document.id,
        "from_version": from_version,
        "to_version": to_version,
        "changes": changes,
        "summary": f"{len(changes)} semantic text change(s) detected between version {from_version} and version {to_version}.",
        "demo_mode": True,
    }
