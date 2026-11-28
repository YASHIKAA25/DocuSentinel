# RAG Pipeline

`POST /api/v1/search` and `/api/v1/rag/ask` use `SearchService` and `GroundedRAGService`.

1. An optional history heuristic expands some follow-up questions using the previous user turn.
2. Search limits document rows to ready documents matching the active workspace scope.
3. It computes term overlap and deterministic hash-vector cosine scores in Python, ranks each list, and combines ranks with reciprocal rank fusion (`k=60`).
4. Search results include document title, version, chunk excerpt, physical PDF page or DOCX structural location, and scores.
5. For analyst answers, retrieved excerpts are marked as untrusted evidence and sent to the configured Groq-compatible provider when enabled.
6. JSON citation IDs are checked against retrieved chunk IDs. Missing support or low retrieval confidence returns an abstention.

## What is not implemented

There is no neural embedding model, database-side PostgreSQL FTS ranking, pgvector ANN index, learned reranker, labeled RAG evaluation set, or measured retrieval/answer quality result. The local “hybrid” score is a prototype blend, not production-grade BM25. LLM answers and citation correctness have not been live-verified in this environment. See `AI_EVALUATION.md` and `KNOWN_LIMITATIONS.md`.
