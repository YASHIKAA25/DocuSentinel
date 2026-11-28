from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import Principal, get_principal
from schemas.search import SearchRequest, SearchResponse
from services.audit_service import record_audit_event
from services.search_service import SearchService

router = APIRouter(tags=["Search & Hybrid Retrieval"])


@router.post("/search", response_model=SearchResponse)
def hybrid_search(
    payload: SearchRequest,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
):
    response = SearchService.search(
        db=db,
        query=payload.query,
        principal=principal,
        top_k=payload.top_k,
        document_type=payload.document_type,
    )

    record_audit_event(
        db=db,
        principal=principal,
        action="Evidence searched",
        resource_type="search",
        details={"query": payload.query, "result_count": len(response.results), "latency_ms": response.latency_ms},
    )
    db.commit()
    return response
