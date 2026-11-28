import re

from services.rag_types import RetrievedChunk


class Reranker:
    """Small deterministic reranker interface; replace with a cross-encoder without changing retrieval."""

    @staticmethod
    def rerank(query: str, candidates: list[RetrievedChunk]) -> list[RetrievedChunk]:
        terms = set(re.findall(r"[a-zA-Z0-9]{3,}", query.lower()))
        for candidate in candidates:
            content_terms = set(re.findall(r"[a-zA-Z0-9]{3,}", candidate.content.lower()))
            coverage = len(terms & content_terms) / max(1, len(terms))
            candidate.rerank_score = round(candidate.fused_score * 0.65 + coverage * 0.35, 6)
        return sorted(candidates, key=lambda item: item.rerank_score, reverse=True)
