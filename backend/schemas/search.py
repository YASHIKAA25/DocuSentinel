from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class Citation(BaseModel):
    chunk_id: Optional[UUID] = None
    document_id: Optional[UUID] = None
    document_title: str
    version: int = 1
    page: Optional[int] = None
    section: Optional[str] = None
    structural_location: Optional[str] = None
    excerpt: str
    score: float = 0.0


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=8, ge=1, le=30)
    document_type: Optional[str] = None
    tags: list[str] = Field(default_factory=list)


class SearchResult(BaseModel):
    citation: Citation
    keyword_score: float
    semantic_score: float
    fused_score: float
    match_reason: str


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    retrieval_mode: str = "hybrid_rrf"
    latency_ms: float
