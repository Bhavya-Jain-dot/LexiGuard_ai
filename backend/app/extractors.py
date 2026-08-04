from __future__ import annotations

import re
from dataclasses import dataclass
from io import BytesIO


class UnsupportedDocument(ValueError):
    pass


@dataclass
class ExtractedText:
    text: str
    pages: int
    method: str


def extract_text(filename: str, content: bytes) -> ExtractedText:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix in {"txt", "md", "csv"}:
        return ExtractedText(content.decode("utf-8", errors="replace"), 1, "plain_text")
    if suffix == "docx":
        try:
            from docx import Document
            document = Document(BytesIO(content))
            return ExtractedText("\n".join(paragraph.text for paragraph in document.paragraphs), 1, "docx")
        except Exception as error:  # malformed documents should yield a clear client error
            raise UnsupportedDocument(f"The DOCX file could not be read: {error}") from error
    if suffix == "pdf":
        try:
            import fitz
            pdf = fitz.open(stream=content, filetype="pdf")
            text = "\n".join(page.get_text("text") for page in pdf)
            if len(re.sub(r"\s+", "", text)) < 30:
                raise UnsupportedDocument("This appears to be a scanned PDF. Install PaddleOCR in the production OCR worker to process image-only PDFs.")
            return ExtractedText(text, len(pdf), "native_pdf")
        except UnsupportedDocument:
            raise
        except Exception as error:
            raise UnsupportedDocument(f"The PDF could not be read: {error}") from error
    if suffix in {"png", "jpg", "jpeg", "tiff"}:
        raise UnsupportedDocument("Image OCR is configured as a worker capability. Use a text-based PDF/DOCX for this local demo or enable PaddleOCR in deployment.")
    raise UnsupportedDocument("Use a PDF, DOCX, TXT, Markdown, or CSV contract.")


def normalise(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
