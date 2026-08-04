from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from ..analyzer import analyse_document
from ..schemas import EvaluationRecord, EvaluationResult


def _normalise(values: list[str]) -> set[str]:
    return {value.lower().strip() for value in values}


def evaluate(records: list[EvaluationRecord]) -> EvaluationResult:
    started = time.perf_counter()
    true_positive = false_positive = false_negative = risk_hits = risk_total = missing_hits = missing_total = 0
    details: list[dict] = []
    for index, record in enumerate(records):
        result = analyse_document(f"evaluation-{index}.txt", record.text, 1, "plain_text")
        found = _normalise([clause.title for clause in result.clauses])
        expected = _normalise(record.expected_clauses)
        true_positive += len(found & expected)
        false_positive += len(found - expected)
        false_negative += len(expected - found)
        expected_risks = _normalise(record.expected_risks)
        found_risks = _normalise([risk.title for risk in result.risks])
        risk_hits += len(found_risks & expected_risks)
        risk_total += len(expected_risks)
        expected_missing = _normalise(record.expected_missing_clauses)
        found_missing = _normalise([clause.title for clause in result.missing_clauses])
        missing_hits += len(found_missing & expected_missing)
        missing_total += len(expected_missing)
        details.append({"record": index, "found_clauses": sorted(found), "expected_clauses": sorted(expected), "risk_score": result.risk_score})
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
    elapsed = max(time.perf_counter() - started, .001)
    return EvaluationResult(records=len(records), clause_precision=round(precision, 4), clause_recall=round(recall, 4), clause_f1=round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0.0, risk_accuracy=round(risk_hits / risk_total, 4) if risk_total else 1.0, missing_clause_accuracy=round(missing_hits / missing_total, 4) if missing_total else 1.0, average_latency_ms=round(elapsed * 1000 / len(records), 2), throughput_docs_per_second=round(len(records) / elapsed, 2), details=details)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate LexiGuard against JSONL legal-clause data")
    parser.add_argument("--dataset", required=True, type=Path)
    args = parser.parse_args()
    records = [EvaluationRecord.model_validate(json.loads(line)) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    print(evaluate(records).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
