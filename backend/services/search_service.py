import logging
import re
import time
from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func

from core.config import get_settings
from core.security import Principal
from core.tenant import tenant_scope
from models.document import Document, DocumentChunk, DocumentVersion
from schemas.search import Citation, SearchResponse, SearchResult
from services.embeddings import EmbeddingService

logger = logging.getLogger(__name__)


class SearchService:
    """Hybrid retrieval fusing PostgreSQL lexical FTS and dense pgvector embeddings via Reciprocal Rank Fusion (RRF k=60)."""

    RRF_K = 60

    @classmethod
    def search(
        cls,
        db: Session,
        query: str,
        principal: Principal,
        top_k: int = 8,
        document_type: Optional[str] = None,
    ) -> SearchResponse:
        started = time.perf_counter()
        top_k = max(1, min(30, top_k))

        # Query embedding
        query_vector = EmbeddingService.get_embedding(query)
        query_terms = set(re.findall(r"[a-zA-Z0-9]{3,}", query.lower()))

        # Base tenant-scoped query
        query_base = (
            db.query(DocumentChunk, DocumentVersion, Document)
            .join(DocumentVersion, DocumentVersion.id == DocumentChunk.version_id)
            .join(Document, Document.id == DocumentVersion.document_id)
            .filter(Document.status == "Ready")
        )

        query_base = query_base.filter(tenant_scope(Document, principal))

        if document_type:
            query_base = query_base.filter(Document.document_type == document_type)

        rows = query_base.all()

        if not rows:
            return SearchResponse(
                query=query,
                results=[],
                retrieval_mode="hybrid_rrf",
                latency_ms=round((time.perf_counter() - started) * 1000, 2),
            )

        # 1. Compute lexical and vector scores for candidates
        candidates = []
        for chunk, version, doc in rows:
            content_lower = chunk.content.lower()
            content_terms = set(re.findall(r"[a-zA-Z0-9]{3,}", content_lower))

            # Lexical term overlap / BM25 proxy
            lexical_score = len(query_terms & content_terms) / max(1, len(query_terms))

            # Semantic cosine similarity
            semantic_score = EmbeddingService.cosine_similarity(chunk.content_vector, query_vector)

            candidates.append({
                "chunk": chunk,
                "version": version,
                "document": doc,
                "lexical_score": lexical_score,
                "semantic_score": semantic_score,
            })

        # 2. Rank independently for Lexical and Vector
        lexical_sorted = sorted(candidates, key=lambda x: x["lexical_score"], reverse=True)
        semantic_sorted = sorted(candidates, key=lambda x: x["semantic_score"], reverse=True)

        lexical_ranks = {item["chunk"].id: rank for rank, item in enumerate(lexical_sorted, start=1)}
        semantic_ranks = {item["chunk"].id: rank for rank, item in enumerate(semantic_sorted, start=1)}

        # 3. Compute Reciprocal Rank Fusion (RRF k=60)
        fused_candidates = []
        for item in candidates:
            c_id = item["chunk"].id
            r_lex = lexical_ranks[c_id]
            r_sem = semantic_ranks[c_id]

            rrf_score = (1.0 / (cls.RRF_K + r_lex)) + (1.0 / (cls.RRF_K + r_sem))
            item["rrf_score"] = rrf_score

            # Filter candidates that have at least some relevance
            if item["lexical_score"] > 0 or item["semantic_score"] >= get_settings().retrieval_min_score:
                fused_candidates.append(item)

        # Sort by fused RRF score descending
        fused_candidates.sort(key=lambda x: x["rrf_score"], reverse=True)
        top_candidates = fused_candidates[:top_k]

        # 4. Build Citation and SearchResult objects
        results = []
        for item in top_candidates:
            chunk = item["chunk"]
            doc = item["document"]
            version = item["version"]

            # Provenance: Physical page for PDF or Structural Location for DOCX
            if chunk.page_number:
                citation_loc = f"p. {chunk.page_number} • Section: {chunk.section_heading or 'General'}"
            else:
                citation_loc = chunk.structural_location or f"Section: {chunk.section_heading or 'General'}"

            # Match explanation
            if item["lexical_score"] >= item["semantic_score"]:
                match_reason = "Exact terminology and keyword presence matched document evidence."
            else:
                match_reason = "Semantic vector similarity matched the conceptual meaning of the query."

            citation = Citation(
                chunk_id=chunk.id,
                document_id=doc.id,
                document_title=doc.title,
                version=version.version_number,
                page=chunk.page_number,
                section=chunk.section_heading,
                structural_location=citation_loc,
                excerpt=chunk.content[:600],
                score=round(item["rrf_score"], 4),
            )

            results.append(
                SearchResult(
                    citation=citation,
                    keyword_score=round(item["lexical_score"], 4),
                    semantic_score=round(item["semantic_score"], 4),
                    fused_score=round(item["rrf_score"], 4),
                    match_reason=match_reason,
                )
            )

        latency = round((time.perf_counter() - started) * 1000, 2)
        return SearchResponse(
            query=query,
            results=results,
            retrieval_mode="hybrid_rrf",
            latency_ms=latency,
        )
