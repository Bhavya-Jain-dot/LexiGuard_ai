from __future__ import annotations

import difflib
import re
from collections import Counter
from datetime import datetime, timezone

from .analyzer import keyword_score, risk_counts
from .schemas import Answer, Change, Clause, Comparison, DashboardStats, DocumentAnalysis, Evidence, SearchResult


def _has_material_wording_change(before: str, after: str) -> bool:
    """Catch legally meaningful small edits that a character-similarity score misses."""
    before_tokens = set(re.findall(r"[a-z0-9]+", before.lower()))
    after_tokens = set(re.findall(r"[a-z0-9]+", after.lower()))
    changed = before_tokens ^ after_tokens
    material = {
        "unlimited", "cap", "capped", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
        "day", "days", "month", "months", "year", "years", "net", "only", "immediately", "fee", "fees", "payment",
        "terminate", "termination", "own", "owns", "ownership", "renew", "renewal", "automatic", "notice", "security", "breach",
        "gdpr", "personal", "data", "indemnify", "arbitration",
    }
    return bool(changed & material)


def public_document(document: DocumentAnalysis) -> dict:
    return document.model_dump(mode="json", exclude={"source_text"})


def answer_question(document: DocumentAnalysis, question: str) -> Answer:
    candidates = [(keyword_score(question, clause.text), clause) for clause in document.clauses]
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    strongest = [pair for pair in candidates if pair[0] >= 0.2][:2]
    if not strongest:
        return Answer(answer="I could not find evidence in this contract that answers that question. Try using a clause name or a more specific term.", citations=[], grounded=False)
    citations = [Evidence(clause_id=clause.id, quote=clause.text, page=clause.page) for _, clause in strongest]
    names = " and ".join(clause.title for _, clause in strongest)
    answer = f"Based only on the uploaded contract, the most relevant evidence is in the {names} clause{'' if len(strongest) == 1 else 's'}. {strongest[0][1].text}"
    return Answer(answer=answer, citations=citations, grounded=True)


def search_documents(documents: list[DocumentAnalysis], query: str) -> list[SearchResult]:
    results: list[SearchResult] = []
    for document in documents:
        seen: set[str] = set()
        for clause in document.clauses:
            score = keyword_score(query, clause.text)
            if score >= 0.16:
                results.append(SearchResult(document_id=document.id, filename=document.filename, clause_id=clause.id, clause_title=clause.title, excerpt=clause.text[:320], score=round(score, 2)))
                seen.add(clause.text)
        # Search independent passages too. Not every useful concept has a named
        # clause (for example, "data retention" may sit within a privacy schedule).
        for passage_number, passage in enumerate(document.source_text.split("\n\n"), start=1):
            passage = passage.strip()
            if len(passage) < 20 or passage in seen:
                continue
            score = keyword_score(query, passage)
            if score >= 0.16:
                title = passage.split(".", 1)[0][:80] or "Document passage"
                results.append(SearchResult(document_id=document.id, filename=document.filename, clause_id=f"passage-{passage_number}", clause_title=title, excerpt=passage[:320], score=round(score, 2)))
    return sorted(results, key=lambda item: item.score, reverse=True)[:40]


def compare_documents(baseline: DocumentAnalysis, revised: DocumentAnalysis) -> Comparison:
    before = {clause.title: clause for clause in baseline.clauses}
    after = {clause.title: clause for clause in revised.clauses}
    changes: list[Change] = []
    focus = ["Payment Terms", "Limitation of Liability", "Termination", "Intellectual Property", "Confidentiality", "Renewal", "Data Privacy"]
    for area in focus:
        old, new = before.get(area), after.get(area)
        if not old and new:
            changes.append(Change(area=area, type="added", after=new.text, implication=f"The revised draft adds a detectable {area.lower()} provision; review the allocation it creates."))
        elif old and not new:
            changes.append(Change(area=area, type="removed", before=old.text, implication=f"The revised draft removes the prior {area.lower()} language, which may leave a material protection gap."))
        elif old and new and old.text != new.text:
            similarity = difflib.SequenceMatcher(None, old.text.lower(), new.text.lower()).ratio()
            if similarity < 0.93 or _has_material_wording_change(old.text, new.text):
                changes.append(Change(area=area, type="modified", before=old.text, after=new.text, implication=f"The {area.lower()} provision changed materially (text similarity {similarity:.0%}); compare the obligations, caps, and deadlines carefully."))
    if not changes:
        summary = "No material changes were detected in the primary legal clauses covered by this comparison. This is a heuristic result; review full text before relying on it."
    else:
        summary = f"Detected {len(changes)} material clause change(s) between {baseline.filename} and {revised.filename}. Changes are limited to the highest-impact contract areas."
    return Comparison(baseline_id=baseline.id, revised_id=revised.id, summary=summary, changes=changes)


def dashboard_stats(documents: list[DocumentAnalysis]) -> DashboardStats:
    now = datetime.now(timezone.utc)
    reviewed = [document for document in documents if document.created_at.year == now.year and document.created_at.month == now.month]
    categories = Counter(document.category for document in documents)
    clauses = Counter(clause.title for document in documents for clause in document.clauses)
    confidence = Counter("High (≥80%)" if clause.confidence >= .8 else "Medium (60–79%)" if clause.confidence >= .6 else "Low (<60%)" for document in documents for clause in document.clauses)
    count = len(documents)
    return DashboardStats(
        total_contracts=count, reviewed_this_month=len(reviewed),
        average_processing_seconds=round(sum(document.processing_ms for document in documents) / count / 1000, 2) if count else 0,
        average_risk_score=round(sum(document.risk_score for document in documents) / count, 1) if count else 0,
        review_completion_rate=100.0 if count else 0.0,
        categories=dict(categories), risks=risk_counts(documents), clause_frequency=dict(clauses.most_common(8)), confidence_distribution=dict(confidence),
    )
