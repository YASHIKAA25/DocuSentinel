import csv
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field
from services.ocr import PluggableOCREngine


class DocumentBlock(BaseModel):
    block_type: str = "paragraph"
    text: str = Field(min_length=1)
    page_number: Optional[int] = None  # Physical PDF page number, None for DOCX
    section_heading: Optional[str] = None
    structural_location: Optional[str] = None  # DOCX: "Heading Path > Paragraph #N"
    bbox: Optional[list[float]] = None
    metadata: dict = Field(default_factory=dict)


class ParsedDocument(BaseModel):
    blocks: list[DocumentBlock]
    page_count: int
    plain_text: str
    requires_ocr: bool = False
    metadata: dict = Field(default_factory=dict)


@dataclass
class DocumentParser:
    """Normalizes supported document formats preserving physical pages for PDF and structural coordinates for DOCX."""

    MAX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024  # 100 MB zip-bomb limit

    @staticmethod
    def parse(file_path: str, filename: str, mime_type: Optional[str] = None) -> ParsedDocument:
        suffix = Path(filename).suffix.lower()
        if suffix == ".pdf":
            return DocumentParser._parse_pdf(file_path)
        if suffix == ".docx":
            return DocumentParser._parse_docx(file_path)
        if suffix in {".csv", ".xlsx"}:
            return DocumentParser._parse_table(file_path, suffix)
        if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
            return DocumentParser._parse_image(file_path)
        return DocumentParser._parse_text(file_path)

    @staticmethod
    def _parse_text(file_path: str) -> ParsedDocument:
        text = Path(file_path).read_text(encoding="utf-8", errors="replace")
        blocks = DocumentParser._paragraph_blocks(text, 1)
        return ParsedDocument(blocks=blocks, page_count=1, plain_text=text.strip())

    @staticmethod
    def _parse_pdf(file_path: str) -> ParsedDocument:
        try:
            from pypdf import PdfReader

            reader = PdfReader(file_path)
            blocks: list[DocumentBlock] = []
            page_texts: list[str] = []
            ocr_needed = False

            for page_number, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                # If page text is very sparse or empty, trigger OCR fallback for this physical page
                if len(text) < 20:
                    ocr_text = PluggableOCREngine.extract_text_from_pdf_page(page)
                    if ocr_text:
                        text = ocr_text
                    else:
                        ocr_needed = True

                page_texts.append(text)
                if text:
                    blocks.extend(DocumentParser._paragraph_blocks(text, page_number))

            return ParsedDocument(
                blocks=blocks,
                page_count=max(1, len(reader.pages)),
                plain_text="\n\n".join(t for t in page_texts if t),
                requires_ocr=ocr_needed and not any(page_texts),
            )
        except Exception as exc:
            return ParsedDocument(
                blocks=[],
                page_count=0,
                plain_text="",
                requires_ocr=True,
                metadata={"parser_error": str(exc)},
            )

    @staticmethod
    def _validate_docx_zip_safety(file_path: str) -> None:
        """Protects against zip bombs and decompression expansion attacks."""
        total_size = 0
        with zipfile.ZipFile(file_path, "r") as zf:
            for info in zf.infolist():
                total_size += info.file_size
                if total_size > DocumentParser.MAX_UNCOMPRESSED_BYTES:
                    raise ValueError("DOCX exceeds maximum decompression limit (possible decompression bomb).")

    @staticmethod
    def _parse_docx(file_path: str) -> ParsedDocument:
        DocumentParser._validate_docx_zip_safety(file_path)

        from docx import Document

        doc = Document(file_path)
        blocks: list[DocumentBlock] = []
        heading_hierarchy: list[str] = []
        para_counter = 0

        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue

            style_name = paragraph.style.name.lower()
            if style_name.startswith("heading"):
                # Track heading path
                heading_hierarchy = [text]
                blocks.append(
                    DocumentBlock(
                        block_type="heading",
                        text=text,
                        page_number=None,  # Never synthetic page numbers for DOCX
                        section_heading=text,
                        structural_location=f"Heading: {text}",
                    )
                )
            else:
                para_counter += 1
                heading_path = " > ".join(heading_hierarchy) if heading_hierarchy else "General"
                structural_loc = f"{heading_path} • Para #{para_counter}"
                blocks.append(
                    DocumentBlock(
                        block_type="paragraph",
                        text=text,
                        page_number=None,  # Never synthetic page numbers for DOCX
                        section_heading=heading_hierarchy[-1] if heading_hierarchy else None,
                        structural_location=structural_loc,
                        metadata={"paragraph_index": para_counter, "heading_path": heading_path},
                    )
                )

        plain_text = "\n".join(b.text for b in blocks)
        return ParsedDocument(blocks=blocks, page_count=1, plain_text=plain_text)

    @staticmethod
    def _parse_table(file_path: str, suffix: str) -> ParsedDocument:
        rows: list[str] = []
        if suffix == ".csv":
            with Path(file_path).open(encoding="utf-8", errors="replace", newline="") as handle:
                rows = [" | ".join(cell.strip() for cell in row) for row in csv.reader(handle)]
        else:
            from openpyxl import load_workbook

            workbook = load_workbook(file_path, read_only=True, data_only=True)
            for sheet in workbook.worksheets:
                rows.append(f"Sheet: {sheet.title}")
                rows.extend(" | ".join(str(value or "").strip() for value in row) for row in sheet.iter_rows(values_only=True))
        rows = [row for row in rows if row.strip()]
        text = "\n".join(rows)
        return ParsedDocument(
            blocks=[DocumentBlock(block_type="table", text=text, page_number=1, structural_location="Table Sheet", metadata={"row_count": len(rows)})] if text else [],
            page_count=1,
            plain_text=text,
        )

    @staticmethod
    def _parse_image(file_path: str) -> ParsedDocument:
        text = PluggableOCREngine.extract_text_from_image(file_path)
        blocks = DocumentParser._paragraph_blocks(text, 1) if text else []
        return ParsedDocument(
            blocks=blocks,
            page_count=1,
            plain_text=text,
            requires_ocr=not bool(text),
        )

    @staticmethod
    def _paragraph_blocks(text: str, page_number: Optional[int]) -> list[DocumentBlock]:
        blocks: list[DocumentBlock] = []
        current_heading: Optional[str] = None
        for raw in re.split(r"\n\s*\n|\n", text or ""):
            value = re.sub(r"\s+", " ", raw).strip()
            if not value:
                continue
            is_heading = len(value) < 100 and (
                value.isupper() or bool(re.match(r"^(section|article|clause|schedule|appendix)\s+[\w.-]+", value, re.I))
            )
            block_type = "heading" if is_heading else "paragraph"
            if block_type == "heading":
                current_heading = value
            blocks.append(
                DocumentBlock(
                    block_type=block_type,
                    text=value,
                    page_number=page_number,
                    section_heading=current_heading,
                    structural_location=f"Page {page_number} • {current_heading or 'General'}" if page_number else None,
                )
            )
        return blocks
