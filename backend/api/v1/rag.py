from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import Principal, get_principal
from schemas.rag import AnalystRequest, AnalystResponse
from services.audit_service import record_audit_event
from services.rag_service import GroundedRAGService

router = APIRouter(tags=["Grounded GenAI & RAG Analyst"])


@router.post("/rag/ask", response_model=AnalystResponse)
@router.post("/analyst", response_model=AnalystResponse)
def ask_analyst(
    payload: AnalystRequest,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    response = GroundedRAGService.answer_question(
        db=db,
        query=payload.query,
        principal=principal,
        top_k=payload.top_k,
        document_type=payload.document_type,
        session_id=payload.session_id,
        conversation_history=payload.conversation_history,
    )

    record_audit_event(
        db=db,
        principal=principal,
        action="AI Analyst question asked",
        resource_type="rag",
        details={
            "query": payload.query,
            "citations_returned": len(response.citations),
            "insufficient_evidence": response.insufficient_evidence,
            "confidence": response.confidence,
            "model": response.model,
        },
    )
    db.commit()
    return response
