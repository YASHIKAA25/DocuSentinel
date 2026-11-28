from typing import Optional
from pydantic import BaseModel, Field

from schemas.search import Citation


class AnalystRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=8, ge=1, le=30)
    document_type: Optional[str] = None
    session_id: Optional[str] = None
    conversation_history: list[dict] = Field(default_factory=list)


class AnalystResponse(BaseModel):
    answer: str
    confidence: float
    insufficient_evidence: bool
    citations: list[Citation]
    query: str
    model: str
    demo_mode: bool
    latency_ms: float
    request_id: str
