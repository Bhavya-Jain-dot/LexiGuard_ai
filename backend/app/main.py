from __future__ import annotations

import asyncio
import csv
import io
import time
from collections import defaultdict, deque
from datetime import datetime

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from .analyzer import analyse_document
from .config import settings
from .evaluation.runner import evaluate
from .extractors import UnsupportedDocument, extract_text, normalise
from .gemini import enhance_summary
from .repository import DocumentRepository
from .schemas import CompareRequest, EvaluationRequest, QuestionRequest
from .services import answer_question, compare_documents, dashboard_stats, public_document, search_documents

app = FastAPI(title="LexiGuard AI API", version="1.0.0", description="Evidence-first legal document intelligence API", openapi_tags=[{"name": "documents", "description": "Upload, inspect, question and export contracts."}, {"name": "intelligence", "description": "Search, comparison and evaluation."}])
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
repository = DocumentRepository()
_rate_windows: dict[str, deque[float]] = defaultdict(deque)


async def rate_limit(request: Request) -> None:
    key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = _rate_windows[key]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= 90:
        raise HTTPException(429, "Rate limit exceeded. Please wait a minute and try again.")
    window.append(now)


@app.exception_handler(UnsupportedDocument)
async def unsupported_document_handler(_: Request, error: UnsupportedDocument) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error), "code": "unsupported_document"})


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok", "service": settings.app_name, "time": datetime.utcnow().isoformat() + "Z"}


@app.get("/api/v1/dashboard", dependencies=[Depends(rate_limit)], tags=["intelligence"])
def get_dashboard() -> dict:
    return dashboard_stats(repository.list()).model_dump()


@app.get("/api/v1/documents", dependencies=[Depends(rate_limit)], tags=["documents"])
def list_documents() -> list[dict]:
    return [public_document(document) for document in repository.list()]


@app.get("/api/v1/documents/{document_id}", dependencies=[Depends(rate_limit)], tags=["documents"])
def get_document(document_id: str) -> dict:
    document = repository.get(document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    return public_document(document)


@app.post("/api/v1/documents/analyze", dependencies=[Depends(rate_limit)], tags=["documents"])
async def analyze_documents(files: list[UploadFile] = File(..., description="PDF, DOCX, TXT, Markdown, CSV, PNG, JPG, JPEG, or TIFF contract files")) -> list[dict]:
    if len(files) > 10:
        raise HTTPException(422, "Upload up to 10 documents at a time.")
    analysed = []
    for uploaded in files:
        content = await uploaded.read()
        if len(content) > 25 * 1024 * 1024:
            raise HTTPException(413, f"{uploaded.filename} is larger than the 25 MB limit.")
        extracted = extract_text(uploaded.filename or "untitled.txt", content)
        analysis = await asyncio.to_thread(analyse_document, uploaded.filename or "untitled.txt", normalise(extracted.text), extracted.pages, extracted.method, extracted.tables, extracted.ocr_average_confidence)
        findings = "; ".join(f"{risk.severity}: {risk.title}" for risk in analysis.risks)
        analysis.summary = await enhance_summary(analysis.source_text, findings, analysis.summary)
        repository.save(analysis)
        analysed.append(public_document(analysis))
    return analysed


@app.post("/api/v1/documents/{document_id}/questions", dependencies=[Depends(rate_limit)], tags=["documents"])
def ask_question(document_id: str, request: QuestionRequest) -> dict:
    document = repository.get(document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    return answer_question(document, request.question).model_dump()


@app.get("/api/v1/documents/{document_id}/export/{format}", dependencies=[Depends(rate_limit)], tags=["documents"])
def export_document(document_id: str, format: str) -> Response:
    document = repository.get(document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    payload = public_document(document)
    stem = document.filename.rsplit(".", 1)[0]
    if format == "json":
        return JSONResponse(payload, headers={"Content-Disposition": f'attachment; filename="{stem}-report.json"'})
    if format == "md":
        risk_lines = "\n".join(f"- **{risk.severity.upper()} — {risk.title}:** {risk.explanation}" for risk in document.risks) or "- No material risks detected by the local analyser."
        markdown = f"# LexiGuard report: {document.filename}\n\n## Executive summary\n{document.summary}\n\n**Category:** {document.category}  \n**Risk score:** {document.risk_score}/100\n\n## Risks\n{risk_lines}\n"
        return Response(markdown, media_type="text/markdown", headers={"Content-Disposition": f'attachment; filename="{stem}-report.md"'})
    if format == "xlsx":
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Review Summary"
        sheet.append(["File", document.filename])
        sheet.append(["Category", document.category])
        sheet.append(["Risk score", document.risk_score])
        sheet.append([])
        sheet.append(["Risk", "Severity", "Explanation", "Recommendation"])
        for risk in document.risks:
            sheet.append([risk.title, risk.severity, risk.explanation, risk.recommendation])
        output = io.BytesIO(); workbook.save(output)
        return Response(output.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="{stem}-report.xlsx"'})
    if format == "pdf":
        output = io.BytesIO(); report = canvas.Canvas(output, pagesize=letter); width, height = letter
        y = height - 54
        lines = [f"LexiGuard AI — {document.filename}", f"Category: {document.category} | Risk score: {document.risk_score}/100", "", "Executive summary:"]
        for paragraph in [document.summary] + [f"{risk.severity.upper()}: {risk.title} — {risk.explanation}" for risk in document.risks]:
            lines.extend([paragraph[index:index + 98] for index in range(0, len(paragraph), 98)] or [""])
        for line in lines:
            if y < 48:
                report.showPage(); y = height - 54
            report.drawString(42, y, line); y -= 15
        report.save()
        return Response(output.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{stem}-report.pdf"'})
    raise HTTPException(422, "Supported formats are json, md, xlsx, and pdf.")


@app.get("/api/v1/search", dependencies=[Depends(rate_limit)], tags=["intelligence"])
def search(query: str) -> list[dict]:
    if len(query.strip()) < 2:
        raise HTTPException(422, "Provide at least two search characters.")
    return [item.model_dump() for item in search_documents(repository.list(), query)]


@app.post("/api/v1/compare", dependencies=[Depends(rate_limit)], tags=["intelligence"])
def compare(request: CompareRequest) -> dict:
    baseline, revised = repository.get(request.baseline_id), repository.get(request.revised_id)
    if not baseline or not revised:
        raise HTTPException(404, "One or both documents could not be found.")
    return compare_documents(baseline, revised).model_dump()


@app.post("/api/v1/evaluation/run", dependencies=[Depends(rate_limit)], tags=["intelligence"])
def run_evaluation(request: EvaluationRequest) -> dict:
    return evaluate(request.records).model_dump()
