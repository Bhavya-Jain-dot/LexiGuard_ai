"""Regression tests for LexiGuard's highest-value user workflows."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

import app.main as main
from app.repository import DocumentRepository

FIXTURES = Path(__file__).parents[1] / "fixtures" / "manual-tests"


def client_with_empty_repository(tmp_path: Path) -> TestClient:
    # Prevent tests from creating or reading a user's local contract library.
    main.repository = DocumentRepository(tmp_path / "test-documents.json")
    return TestClient(main.app)


def upload(client: TestClient, name: str) -> dict:
    contents = (FIXTURES / name).read_bytes()
    response = client.post("/api/v1/documents/analyze", files=[("files", (name, contents, "text/plain"))])
    assert response.status_code == 200, response.text
    return response.json()[0]


def test_balanced_nda_review_question_and_exports(tmp_path: Path) -> None:
    client = client_with_empty_repository(tmp_path)
    document = upload(client, "01-balanced-nda.txt")
    assert document["category"] == "NDA"
    assert document["risk_score"] == 0
    assert {"Confidentiality", "Termination", "Governing Law", "Dispute Resolution"}.issubset({clause["title"] for clause in document["clauses"]})

    answer = client.post(f"/api/v1/documents/{document['id']}/questions", json={"question": "Can either party terminate this agreement?"})
    assert answer.status_code == 200
    assert answer.json()["grounded"] is True
    assert answer.json()["citations"]

    for format in ("json", "md", "xlsx", "pdf"):
        exported = client.get(f"/api/v1/documents/{document['id']}/export/{format}")
        assert exported.status_code == 200
        assert len(exported.content) > 100


def test_risk_search_comparison_dashboard_and_evaluation(tmp_path: Path) -> None:
    client = client_with_empty_repository(tmp_path)
    risky = upload(client, "02-high-risk-services.txt")
    risks = {risk["title"] for risk in risky["risks"]}
    assert "Potential unlimited liability" in risks
    assert "Missing Termination" in risks

    version_one = upload(client, "03-saas-version-1.txt")
    version_two = upload(client, "04-saas-version-2.txt")
    privacy = upload(client, "05-data-privacy-search.txt")
    pricing_table = upload(client, "06-contract-pricing-table.csv")
    assert pricing_table["tables"][0]["rows"][0] == ["Service", "Description", "Price (USD)", "Payment Terms"]
    search = client.get("/api/v1/search", params={"query": "GDPR data retention"})
    assert search.status_code == 200
    assert any(result["document_id"] == privacy["id"] for result in search.json())

    comparison = client.post("/api/v1/compare", json={"baseline_id": version_one["id"], "revised_id": version_two["id"]})
    assert comparison.status_code == 200
    assert {change["area"] for change in comparison.json()["changes"]}.intersection({"Payment Terms", "Limitation of Liability", "Termination", "Intellectual Property", "Data Privacy", "Renewal"})

    dashboard = client.get("/api/v1/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["total_contracts"] == 5

    benchmark = client.post("/api/v1/evaluation/run", json={"records": [{"text": "Confidential Information shall not be disclosed. This Agreement is governed by the laws of New York. Either party may terminate on written notice. Disputes shall be resolved by arbitration.", "expected_clauses": ["Confidentiality", "Governing Law", "Termination", "Dispute Resolution", "Arbitration"], "expected_risks": [], "expected_missing_clauses": []}]})
    assert benchmark.status_code == 200
    assert benchmark.json()["clause_f1"] >= 0.9
