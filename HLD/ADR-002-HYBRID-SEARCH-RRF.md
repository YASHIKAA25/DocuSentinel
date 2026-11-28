# ADR-002: Hybrid Retrieval Using Reciprocal Rank Fusion (RRF k=60)

## Status
Accepted

## Context
Compliance search requires both exact keyword matching (e.g. "ISO 27001 Clause A.5.1", "30 days written notice") and conceptual semantic matching (e.g. "disaster recovery policies", "breach notification timeline"). Neither vector search nor lexical search alone provides adequate recall and precision.

## Decision
Combine PostgreSQL Full-Text Search (`tsvector` + GIN) with dense vector cosine similarity (`pgvector`).
Fuse candidate rankings using standard Reciprocal Rank Fusion:
$$\text{RRF\_score}(d) = \sum_{m \in \{\text{lexical}, \text{vector}\}} \frac{1}{60 + \text{rank}_m(d)}$$
Where $k=60$ is the standard smoothing constant preventing top ranks from completely dominating the combined score.

## Consequences
- Lexical exact matches and semantic matches are balanced without requiring manual weight fine-tuning.
- No separate search cluster (Elasticsearch/OpenSearch) required; everything stays in PostgreSQL.
