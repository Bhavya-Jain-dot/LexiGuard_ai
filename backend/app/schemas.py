from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

Severity = Literal["low", "medium", "high", "critical"]


class Evidence(BaseModel):
    clause_id: str | None = None
    quote: str
    page: int | None = None


class ExtractedField(BaseModel):
    label: str
    value: str | None = None
    confidence: float = Field(ge=0, le=1)
    evidence: Evidence | None = None


class Clause(BaseModel):
    id: str
    title: str
    text: str
    confidence: float = Field(ge=0, le=1)
    page: int | None = None


class ExtractedTable(BaseModel):
    id: str
    page: int | None = None
    rows: list[list[str]]


class Risk(BaseModel):
    id: str
    title: str
    severity: Severity
    explanation: str
    recommendation: str
    clause_ids: list[str] = Field(default_factory=list)


class MissingClause(BaseModel):
    title: str
    severity: Severity
    reason: str


class DocumentAnalysis(BaseModel):
    id: str
    filename: str
    created_at: datetime
    status: Literal["completed", "failed"] = "completed"
    category: str
    category_confidence: float
    page_count: int = 1
    text_length: int
    risk_score: int = Field(ge=0, le=100)
    summary: str
    fields: list[ExtractedField]
    clauses: list[Clause]
    risks: list[Risk]
    missing_clauses: list[MissingClause]
    processing_ms: int
    extraction_method: Literal["native_pdf", "docx", "plain_text", "ocr"]
    ocr_average_confidence: float | None = Field(default=None, ge=0, le=100)
    tables: list[ExtractedTable] = Field(default_factory=list)
    # Stored to support grounded Q&A and re-indexing; API routes exclude it from public responses.
    source_text: str = ""


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class Answer(BaseModel):
    answer: str
    citations: list[Evidence]
    grounded: bool


class CompareRequest(BaseModel):
    baseline_id: str
    revised_id: str


class Change(BaseModel):
    area: str
    type: Literal["added", "removed", "modified"]
    before: str | None = None
    after: str | None = None
    implication: str


class Comparison(BaseModel):
    baseline_id: str
    revised_id: str
    summary: str
    changes: list[Change]


class SearchResult(BaseModel):
    document_id: str
    filename: str
    clause_id: str
    clause_title: str
    excerpt: str
    score: float


class DashboardStats(BaseModel):
    total_contracts: int
    reviewed_this_month: int
    average_processing_seconds: float
    average_risk_score: float
    review_completion_rate: float
    categories: dict[str, int]
    risks: dict[str, int]
    clause_frequency: dict[str, int]
    confidence_distribution: dict[str, int]


class EvaluationRecord(BaseModel):
    text: str
    expected_clauses: list[str] = Field(default_factory=list)
    expected_risks: list[str] = Field(default_factory=list)
    expected_missing_clauses: list[str] = Field(default_factory=list)


class EvaluationRequest(BaseModel):
    records: list[EvaluationRecord] = Field(min_length=1, max_length=1000)


class EvaluationResult(BaseModel):
    records: int
    clause_precision: float
    clause_recall: float
    clause_f1: float
    risk_accuracy: float
    missing_clause_accuracy: float
    average_latency_ms: float
    throughput_docs_per_second: float
    details: list[dict[str, Any]]
