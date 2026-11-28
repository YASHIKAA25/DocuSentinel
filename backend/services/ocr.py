import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class PluggableOCREngine:
    """Pluggable OCR engine adapter with containerized/local Tesseract and safe fallback."""

    @staticmethod
    def extract_text_from_image(image_path: str) -> str:
        try:
            import pytesseract
            from PIL import Image

            img = Image.open(image_path)
            return pytesseract.image_to_string(img).strip()
        except Exception as exc:
            logger.info("Local Tesseract OCR engine not available (%s); returning empty OCR result", exc)
            return ""

    @staticmethod
    def extract_text_from_pdf_page(page) -> str:
        # PyMuPDF or pdf2image render to pixmap, then Tesseract OCR
        try:
            import pytesseract
            from PIL import Image
            import io

            # Try pypdf image extraction or pixmap
            if hasattr(page, "images") and page.images:
                texts = []
                for img_obj in page.images:
                    img = Image.open(io.BytesIO(img_obj.data))
                    txt = pytesseract.image_to_string(img).strip()
                    if txt:
                        texts.append(txt)
                return "\n".join(texts)
        except Exception as exc:
            logger.info("PDF page OCR fallback skipped: %s", exc)
        return ""
