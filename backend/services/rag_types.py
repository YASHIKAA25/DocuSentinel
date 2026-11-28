from dataclasses import dataclass, field
from uuid import UUID


@dataclass
class RetrievedChunk:
    chunk_id: UUID
    document_id: UUID
    document_title: str
    version: int
    page_number: int | None
    section_heading: str | None
    content: str
    semantic_score: float = 0.0
    keyword_score: float = 0.0
    fused_score: float = 0.0
    rerank_score: float = 0.0
    metadata: dict = field(default_factory=dict)
