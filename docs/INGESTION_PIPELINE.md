# Ingestion Pipeline

## Current behavior

1. `POST /api/v1/documents` accepts multipart files and checks extension, declared MIME, byte limit, non-empty content, and PDF signature.
2. `LocalObjectStorage` writes to a tenant-named local directory with a random filename and SHA-256 checksum.
3. The API creates a `Document`, `DocumentVersion`, `DocumentProcessingJob`, and audit event.
4. Celery task `workers.ingestion.process_document_version` calls `services.ingestion.process_version`; enqueue errors currently trigger synchronous processing.
5. `DocumentParser` extracts PDF pages, DOCX paragraphs/headings, CSV/XLSX rows, images when local OCR is available, or UTF-8 text.
6. `SemanticChunker` preserves physical PDF page or DOCX structural provenance and uses bounded character chunks with overlap.
7. `EmbeddingService` currently creates deterministic token-hash vectors (dimension configured as 1536); these are demo/test embeddings, not a semantic model.
8. Chunks, parsed provenance, findings, document status, job status, and audit event are persisted.

## Status and recovery

Jobs have Queued/Running/Completed/Failed/Needs Review states and attempts. Celery config enables late acknowledgement and worker-loss requeue; task retry is bounded. There is no demonstrated dead-letter queue, admin retry API, or recovery scheduler. Scanned PDF pages are not rendered for OCR; if no text or embedded image is extracted, the document needs review.

## Limits

Storage is local, malware scanning is not present, DOCX table extraction is not implemented, and the synchronous fallback is unsuitable for long-running production ingestion. Do not treat `Ready` as validation that extracted evidence is correct; review source pages and excerpts.
