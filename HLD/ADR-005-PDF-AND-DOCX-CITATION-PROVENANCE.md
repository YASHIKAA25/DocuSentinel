# ADR-005: Physical Page Citations for PDF and Structural Provenance for DOCX

## Status
Accepted

## Context
PDF documents possess fixed physical layout pages, making page numbers ($p. X$) accurate and verifiable. However, DOCX documents are flow-based XML documents without fixed pagination independent of client-side printer drivers and font rendering engines. Fabricating synthetic page numbers for DOCX files misleads reviewers and fails citation checks.

## Decision
1. **PDF Documents**: Preserve native physical page numbers ($1, 2, \dots, N$) during text extraction and associate OCR fallback text with the physical page number.
2. **DOCX Documents**: Use structural coordinates (Heading Hierarchy $\to$ Section Title $\to$ Paragraph Index) instead of virtual or estimated page numbers.
3. **Citation Format**:
   - PDF citations output: `p. {page_number} • Section: {heading}`
   - DOCX citations output: `Section: {heading_path} • Paragraph #{para_index}`

## Consequences
- 100% faithful and verifiable citations back to the source document without misleading virtual pages.
