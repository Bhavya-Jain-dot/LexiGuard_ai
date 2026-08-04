"""Evidence-first contract analysis. All conclusions are traceable to extracted text."""
from __future__ import annotations

import re
import time
import uuid
from collections import Counter
from datetime import datetime, timezone

from .schemas import Clause, DocumentAnalysis, Evidence, ExtractedField, ExtractedTable, MissingClause, Risk


CLAUSE_RULES: dict[str, tuple[str, ...]] = {
    "Confidentiality": (r"\bconfidential(?:ity| information)?\b", r"\bnon[ -]?disclosure\b"),
    "Termination": (r"\btermination\b", r"\bterminate(?:d|s|ion)?\b"),
    "Limitation of Liability": (r"\blimit(?:ation|ed)? (?:of )?liabilit", r"\bliability cap\b", r"\bliability\b"),
    "Indemnification": (r"\bindemnif(?:y|ication)\b", r"\bhold harmless\b"),
    "Governing Law": (r"\bgovern(?:ed|ing) law\b", r"\bgoverned by (?:the )?laws? of\b", r"\bgoverned by [^.\n]{0,80}\blaw\b", r"\blaws of the state\b"),
    "Dispute Resolution": (r"\bdispute resolution\b", r"\bdisputes? (?:shall|will) be\b"),
    "Arbitration": (r"\barbitrat(?:e|ion)\b",),
    "Intellectual Property": (r"\bintellectual property\b", r"\bwork product\b", r"\bownership of (?:the )?(?:work|deliverables)\b"),
    "Data Privacy": (r"\bdata (?:privacy|protection|processing)\b", r"\bGDPR\b", r"\bpersonal data\b"),
    "Force Majeure": (r"\bforce majeure\b", r"\bacts of god\b"),
    "Payment Terms": (r"\bpayment (?:terms?|schedule|shall)\b", r"\binvoice(?:s|d)?\b", r"\bfees?\b"),
    "Renewal": (r"\brenew(?:al|ed|s)?\b", r"\bauto(?:matic)?(?:ally)? renew\b"),
    "Warranties": (r"\bwarrant(?:y|ies)\b", r"\bas is\b"),
    "Notices": (r"\bnotices?\s+(?:shall|must|will|under|to)\b", r"\bnotice period\b"),
    "Non-Compete": (r"\bnon[ -]?compete\b", r"\bnon[ -]?solicit\b"),
    "Assignment": (r"\bassign(?:ment|ed)?\b",),
    "Audit Rights": (r"\baudit rights?\b", r"\bright to audit\b"),
    "Insurance": (r"\binsurance\b",),
}

CATEGORY_RULES: dict[str, tuple[str, ...]] = {
    "NDA": ("non-disclosure", "confidential information", "receiving party"),
    "Employment Agreement": ("employee", "employer", "employment", "salary"),
    "SaaS Agreement": ("software as a service", "saas", "subscription services"),
    "Service Agreement": ("services", "service provider", "statement of work"),
    "Vendor Contract": ("vendor", "supplier", "purchase order"),
    "Purchase Agreement": ("purchase", "buyer", "seller"),
    "Lease Agreement": ("lease", "landlord", "tenant", "premises"),
    "Partnership Agreement": ("partnership", "partners", "profit sharing"),
    "Licensing Agreement": ("license", "licensor", "licensee"),
    "Insurance Policy": ("insurance", "insured", "policyholder"),
    "Consulting Agreement": ("consultant", "consulting", "consultancy"),
    "Freelancer Contract": ("freelancer", "independent contractor", "contractor"),
}

REQUIRED_CLAUSES: dict[str, set[str]] = {
    "NDA": {"Confidentiality", "Governing Law", "Termination", "Dispute Resolution"},
    "Employment Agreement": {"Intellectual Property", "Confidentiality", "Payment Terms", "Termination", "Notices"},
    "SaaS Agreement": {"Data Privacy", "Payment Terms", "Limitation of Liability", "Intellectual Property", "Termination"},
    "Service Agreement": {"Payment Terms", "Limitation of Liability", "Indemnification", "Termination", "Governing Law"},
    "Vendor Contract": {"Payment Terms", "Limitation of Liability", "Indemnification", "Termination", "Governing Law"},
    "default": {"Payment Terms", "Termination", "Limitation of Liability", "Governing Law", "Dispute Resolution"},
}


def _excerpt(text: str, start: int, width: int = 520) -> str:
    left = max(0, text.rfind("\n", max(0, start - 120), start))
    right = min(len(text), start + width)
    next_break = text.find("\n\n", start, right)
    if next_break > start + 80:
        right = next_break
    result = re.sub(r"\s+", " ", text[left:right]).strip()
    return result[:700]


def _page_for(text: str, index: int) -> int:
    # Form-feed is emitted by many PDF extractors and gives useful page attribution.
    return text[:index].count("\f") + 1


def _classify(text: str) -> tuple[str, float]:
    lower = text.lower()
    scores = {category: sum(lower.count(term) for term in terms) for category, terms in CATEGORY_RULES.items()}
    category, score = max(scores.items(), key=lambda item: item[1])
    if score == 0:
        return "Commercial Agreement", 0.42
    total = sum(scores.values()) or 1
    return category, round(min(0.98, 0.55 + score / total * 0.4), 2)


def extract_clauses(text: str) -> list[Clause]:
    clauses: list[Clause] = []
    for title, patterns in CLAUSE_RULES.items():
        # Prefer a numbered or stand-alone clause heading. This prevents words such
        # as "renewal" inside a payment sentence from being mistaken for the actual
        # Renewal section later in the document.
        heading = re.search(r"(?im)^\s*(?:\d+(?:\.\d+)*\.?\s+)?" + re.escape(title) + r"\b", text)
        match = heading or next((found for pattern in patterns if (found := re.search(pattern, text, re.IGNORECASE))), None)
        if not match:
            continue
        excerpt = _excerpt(text, match.start())
        confidence = 0.94 if re.search(r"(?:^|\n)\s*(?:\d+(?:\.\d+)*\.?\s*)?" + re.escape(title), text[match.start() - 60:match.start() + 120], re.I) else 0.82
        clauses.append(Clause(id=f"clause-{len(clauses) + 1}", title=title, text=excerpt, confidence=confidence, page=_page_for(text, match.start())))
    return clauses


def _match_value(patterns: tuple[str, ...], text: str, label: str) -> ExtractedField:
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match:
            value = re.sub(r"\s+", " ", match.group(1)).strip(" ,.;:")
            return ExtractedField(label=label, value=value[:200], confidence=0.82, evidence=Evidence(quote=_excerpt(text, match.start(), 260), page=_page_for(text, match.start())))
    return ExtractedField(label=label, value=None, confidence=0.0, evidence=None)


def extract_fields(text: str, clauses: list[Clause]) -> list[ExtractedField]:
    fields = [
        _match_value((r"(?:made|entered into) (?:on|as of)\s+([^,\n.]{6,80})", r"effective date\s*[:\-]?\s*([^\n.]{4,80})"), text, "Effective date"),
        _match_value((r"(?:expire|expiration)(?:s| date)?\s*(?:on|is|:)\s*([^,\n.]{4,100})",), text, "Expiration date"),
        _match_value((r"(?:governed by|governing law(?: is)?)\s+(?:the )?(?:laws? of )?([^,.\n]{3,100})",), text, "Governing law"),
        _match_value((r"(?:between)\s+(.{3,140}?)\s+(?:and|, hereinafter)",), text, "Parties"),
    ]
    mapping = {"Payment terms": "Payment Terms", "Renewal terms": "Renewal", "Termination": "Termination", "Data privacy": "Data Privacy", "Intellectual property": "Intellectual Property"}
    by_title = {clause.title: clause for clause in clauses}
    for label, title in mapping.items():
        clause = by_title.get(title)
        fields.append(ExtractedField(label=label, value=clause.text if clause else None, confidence=clause.confidence if clause else 0.0, evidence=Evidence(clause_id=clause.id, quote=clause.text, page=clause.page) if clause else None))
    return fields


def _risk(title: str, severity: str, explanation: str, recommendation: str, clause: Clause | None = None) -> Risk:
    return Risk(id=f"risk-{uuid.uuid4().hex[:8]}", title=title, severity=severity, explanation=explanation, recommendation=recommendation, clause_ids=[clause.id] if clause else [])


def assess_risks(text: str, clauses: list[Clause], required: set[str]) -> tuple[list[Risk], list[MissingClause]]:
    indexed = {clause.title: clause for clause in clauses}
    risks: list[Risk] = []
    missing: list[MissingClause] = []
    for clause_name in sorted(required - indexed.keys()):
        severity = "high" if clause_name in {"Limitation of Liability", "Termination", "Data Privacy"} else "medium"
        missing.append(MissingClause(title=clause_name, severity=severity, reason=f"No evidence of a {clause_name.lower()} clause was found in this contract."))
        risks.append(_risk(f"Missing {clause_name}", severity, f"The document does not contain a detectable {clause_name.lower()} clause, creating an allocation or enforcement gap.", f"Add a tailored {clause_name.lower()} provision and have qualified counsel review the final wording."))

    liability = indexed.get("Limitation of Liability")
    if liability and re.search(r"unlimited|without limitation|no (?:maximum|cap)", liability.text, re.I):
        risks.append(_risk("Potential unlimited liability", "critical", "The liability language appears to remove or omit a financial cap, potentially exposing a party to uncapped losses.", "Cap aggregate liability to a defined amount and state the limited exceptions explicitly.", liability))
    payment = indexed.get("Payment Terms")
    if payment and not re.search(r"\$|\b(?:net|within|days?|monthly|annual|invoice)\b", payment.text, re.I):
        risks.append(_risk("Vague payment schedule", "medium", "Payment is referenced but the extracted provision lacks a clear amount, due date, or billing cadence.", "Specify fees, invoicing cadence, due dates, taxes, and consequences of late payment.", payment))
    arbitration = indexed.get("Arbitration")
    if arbitration and re.search(r"\b(?:sole|exclusive|mandatory)\b|\bwaiv(?:e|er|es)\b", arbitration.text, re.I):
        risks.append(_risk("Restrictive arbitration provision", "medium", "The arbitration wording may restrict court access or remedies for one or both parties.", "Confirm the forum, rules, costs, venue, and any carve-outs are balanced for the intended transaction.", arbitration))
    renewal = indexed.get("Renewal")
    if renewal and re.search(r"automatic|auto[ -]?renew", renewal.text, re.I) and not re.search(r"notice|days?", renewal.text, re.I):
        risks.append(_risk("Automatic renewal without clear notice", "medium", "An automatic renewal is detectable but the provision does not clearly state a notice or opt-out period.", "State the renewal period and a conspicuous written notice deadline for non-renewal.", renewal))
    privacy = indexed.get("Data Privacy")
    if privacy and not re.search(r"security|breach|process|GDPR|personal data", privacy.text, re.I):
        risks.append(_risk("Thin privacy safeguards", "medium", "Data privacy is mentioned without a clear treatment of security, processing roles, or breach response.", "Add a data processing schedule describing permitted use, safeguards, incident notification, and deletion/return.", privacy))
    return risks, missing


def _summary(category: str, fields: list[ExtractedField], clauses: list[Clause], risks: list[Risk]) -> str:
    available = {field.label: field.value for field in fields if field.value}
    parties = available.get("Parties") or "The contracting parties"
    commercial_categories = {"Service Agreement", "Vendor Contract", "Purchase Agreement", "Lease Agreement", "SaaS Agreement", "Consulting Agreement", "Freelancer Contract", "Employment Agreement"}
    payment = "Payment obligations are addressed" if "Payment Terms" in {item.title for item in clauses} else ("Payment obligations are not clearly evidenced" if category in commercial_categories else "No commercial payment obligation is evident")
    ending = "Termination terms are included" if "Termination" in {item.title for item in clauses} else "Termination rights need review"
    urgent = next((risk.title.lower() for risk in risks if risk.severity in {"critical", "high"}), None)
    sentence = f"This appears to be a {category} between {parties}. {payment}, and {ending}."
    return f"{sentence} The review found {len(risks)} potential issue(s)" + (f", led by {urgent}" if urgent else "") + ". Review highlighted clauses and obtain legal advice before signing."


def analyse_document(filename: str, text: str, page_count: int, method: str, tables: list[ExtractedTable] | None = None, ocr_average_confidence: float | None = None) -> DocumentAnalysis:
    started = time.perf_counter()
    clean_text = re.sub(r"\r\n?", "\n", text).strip()
    if len(clean_text) < 20:
        raise ValueError("The document has too little readable text to analyse.")
    category, category_confidence = _classify(clean_text)
    clauses = extract_clauses(clean_text)
    fields = extract_fields(clean_text, clauses)
    required = REQUIRED_CLAUSES.get(category, REQUIRED_CLAUSES["default"])
    risks, missing = assess_risks(clean_text, clauses, required)
    weights = {"low": 5, "medium": 12, "high": 22, "critical": 38}
    risk_score = min(100, sum(weights[risk.severity] for risk in risks))
    processing_ms = int((time.perf_counter() - started) * 1000)
    return DocumentAnalysis(
        id=str(uuid.uuid4()), filename=filename, created_at=datetime.now(timezone.utc), category=category,
        category_confidence=category_confidence, page_count=page_count, text_length=len(clean_text), risk_score=risk_score,
        summary=_summary(category, fields, clauses, risks), fields=fields, clauses=clauses, risks=risks,
        missing_clauses=missing, processing_ms=processing_ms, extraction_method=method, source_text=clean_text,
        tables=tables or [], ocr_average_confidence=ocr_average_confidence,
    )


def keyword_score(query: str, clause_text: str) -> float:
    tokens = {token for token in re.findall(r"[a-zA-Z]{3,}", query.lower())}
    document_tokens = set(re.findall(r"[a-zA-Z]{3,}", clause_text.lower()))
    if not tokens:
        return 0.0
    overlap = len(tokens & document_tokens)
    # Synonym groups make simple semantic queries helpful even in local mode.
    synonyms = [{"privacy", "gdpr", "personal", "data"}, {"renewal", "renew", "extension"}, {"payment", "fees", "invoice", "price"}, {"arbitration", "dispute", "tribunal"}]
    if any((tokens & group) and (document_tokens & group) for group in synonyms):
        overlap += 1
    return overlap / len(tokens)


def risk_counts(analyses: list[DocumentAnalysis]) -> dict[str, int]:
    return dict(Counter(risk.title for analysis in analyses for risk in analysis.risks).most_common(6))
