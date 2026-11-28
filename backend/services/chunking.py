from dataclasses import dataclass, field
from typing import Optional

from services.parsing import DocumentBlock, ParsedDocument


@dataclass
class SemanticChunk:
    content: str
    page_number: Optional[int]
    section_heading: Optional[str]
    structural_location: Optional[str]
    block_type: str
    tokens: int = 0
    metadata: dict = field(default_factory=dict)


class SemanticChunker:
    """Document-aware chunking preserving physical PDF pages and DOCX structural provenance."""

    @staticmethod
    def chunk_document(
        parsed_doc: ParsedDocument,
        max_characters: int = 1600,
        overlap_characters: int = 240,  # 15% overlap
    ) -> list[SemanticChunk]:
        chunks: list[SemanticChunk] = []
        buffer: list[DocumentBlock] = []
        buffer_size = 0

        def flush(preserve_overlap: bool = True) -> None:
            nonlocal buffer, buffer_size
            if not buffer:
                return
            first = buffer[0]
            context = "\n".join(block.text for block in buffer).strip()
            token_count = max(1, len(context.split()))
            chunks.append(
                SemanticChunk(
                    content=context,
                    page_number=first.page_number,
                    section_heading=first.section_heading,
                    structural_location=first.structural_location,
                    block_type="table" if any(b.block_type == "table" for b in buffer) else first.block_type,
                    tokens=token_count,
                    metadata={
                        "page_end": buffer[-1].page_number,
                        "block_count": len(buffer),
                        "source_block_types": sorted({b.block_type for b in buffer}),
                        "structural_location": first.structural_location,
                    },
                )
            )

            # Preserve trailing block for overlap only when within the same section and page
            if preserve_overlap and len(buffer) > 1 and overlap_characters > 0:
                last_block = buffer[-1]
                buffer = [last_block] if len(last_block.text) <= overlap_characters else []
                buffer_size = sum(len(b.text) for b in buffer)
            else:
                buffer = []
                buffer_size = 0

        for block in parsed_doc.blocks:
            is_heading = block.block_type == "heading"
            block_size = len(block.text)

            # Page boundary change: flush without cross-page overlap
            if buffer and block.page_number is not None and buffer[-1].page_number is not None and block.page_number != buffer[-1].page_number:
                flush(preserve_overlap=False)
            elif is_heading and buffer:
                flush(preserve_overlap=False)
            elif buffer and buffer_size + block_size > max_characters:
                flush(preserve_overlap=True)

            buffer.append(block)
            buffer_size += block_size
            if block.block_type == "table":
                flush(preserve_overlap=False)
        flush(preserve_overlap=False)
        return chunks
