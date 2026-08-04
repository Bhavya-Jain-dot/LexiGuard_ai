from __future__ import annotations

import csv
import re
import shutil
import subprocess
from dataclasses import dataclass
from io import BytesIO

from .schemas import ExtractedTable


class UnsupportedDocument(ValueError):
    pass


@dataclass
class ExtractedText:
    text: str
    pages: int
    method: str
    tables: list[ExtractedTable]
    ocr_average_confidence: float | None = None


def _extract_tesseract_text(image: bytes) -> tuple[str, float]:
    """Run local Tesseract OCR and retain its confidence values from TSV output."""
    if not shutil.which("tesseract"):
        raise UnsupportedDocument("This is a scanned/image document. Install Tesseract OCR, restart the API, and upload it again. Native PDF, DOCX, TXT, Markdown, and CSV files work without OCR setup.")
    process = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "6", "tsv"], input=image, capture_output=True, timeout=120)
    if process.returncode != 0:
        detail = process.stderr.decode("utf-8", errors="replace").strip()
        raise UnsupportedDocument(f"OCR could not read this file: {detail or 'Tesseract returned an error.'}")
    words: list[str] = []
    confidences: list[float] = []
    for row in csv.DictReader(process.stdout.decode("utf-8", errors="replace").splitlines(), delimiter="\t"):
        word = (row.get("text") or "").strip()
        try:
            confidence = float(row.get("conf") or "-1")
        except ValueError:
            confidence = -1
        if word:
            words.append(word)
            if confidence >= 0:
                confidences.append(confidence)
    text = " ".join(words)
    if len(text) < 20:
        raise UnsupportedDocument("OCR completed but found too little readable text. Use a clearer scan or higher-resolution image.")
    return text, round(sum(confidences) / len(confidences), 1) if confidences else 0.0


def _pdf_tables(pdf: object) -> list[ExtractedTable]:
    tables: list[ExtractedTable] = []
    for page_number, page in enumerate(pdf, start=1):
        try:
            found = page.find_tables().tables
        except (AttributeError, RuntimeError, ValueError):
            continue
        for table in found:
            rows = [[(cell or "").strip() for cell in row] for row in table.extract()]
            if rows and any(any(cell for cell in row) for row in rows):
                tables.append(ExtractedTable(id=f"table-{len(tables) + 1}", page=page_number, rows=rows))
    return tables


def extract_text(filename: str, content: bytes) -> ExtractedText:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix in {"txt", "md"}:
        return ExtractedText(content.decode("utf-8", errors="replace"), 1, "plain_text", [])
    if suffix == "csv":
        decoded = content.decode("utf-8", errors="replace")
        rows = list(csv.reader(decoded.splitlines()))
        tables = [ExtractedTable(id="table-1", page=1, rows=rows)] if rows else []
        return ExtractedText(decoded, 1, "plain_text", tables)
    if suffix == "docx":
        try:
            from docx import Document
            document = Document(BytesIO(content))
            tables = [ExtractedTable(id=f"table-{number}", page=1, rows=[[cell.text.strip() for cell in row.cells] for row in table.rows]) for number, table in enumerate(document.tables, start=1)]
            return ExtractedText("\n".join(paragraph.text for paragraph in document.paragraphs), 1, "docx", tables)
        except Exception as error:
            raise UnsupportedDocument(f"The DOCX file could not be read: {error}") from error
    if suffix == "pdf":
        try:
            import fitz
            pdf = fitz.open(stream=content, filetype="pdf")
            text = "\n".join(page.get_text("text") for page in pdf)
            if len(re.sub(r"\s+", "", text)) < 30:
                ocr_pages: list[str] = []
                confidences: list[float] = []
                for page in pdf:
                    pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    page_text, confidence = _extract_tesseract_text(pixmap.tobytes("png"))
                    ocr_pages.append(page_text)
                    confidences.append(confidence)
                average = round(sum(confidences) / len(confidences), 1) if confidences else None
                return ExtractedText("\f\n".join(ocr_pages), len(pdf), "ocr", [], average)
            return ExtractedText(text, len(pdf), "native_pdf", _pdf_tables(pdf))
        except UnsupportedDocument:
            raise
        except Exception as error:
            raise UnsupportedDocument(f"The PDF could not be read: {error}") from error
    if suffix in {"png", "jpg", "jpeg", "tiff"}:
        text, confidence = _extract_tesseract_text(content)
        return ExtractedText(text, 1, "ocr", [], confidence)
    raise UnsupportedDocument("Use a PDF, DOCX, TXT, Markdown, CSV, PNG, JPG, JPEG, or TIFF contract.")


def normalise(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
