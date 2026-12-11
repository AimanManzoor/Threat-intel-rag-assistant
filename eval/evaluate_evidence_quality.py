"""Compare the offline lookup workflow against fixed analyst review cases."""

import hashlib
import json
from pathlib import Path

from src.evidence_question import run_question

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = Path("eval/evidence_quality_cases_v1.json")
SCOPE = "Offline fixture checks for exact excerpts, routing and tool budgets. Human review is required for broader claims."


def evaluate(raw_reference, *, root=ROOT, runner=run_question):
    reference = json.loads(raw_reference)
    if reference.get("suite_id") != "evidence_quality_v1" or not reference.get("cases"):
        raise ValueError("Missing evidence-quality reference cases")
    rows = []
    for case in reference["cases"]:
        result = runner(case["question"], root=root)
        observed = [
            {
                "source_file": source["source_file"],
                "source_location": source["source_location"],
                "excerpt_sha256": hashlib.sha256(source["excerpt"].encode("utf-8")).hexdigest(),
            }
            for source in result["sources"]
        ]
        expected = case["expected_evidence"]
        checks = {
            "status": result["status"] == case["expected_status"],
            "source_and_excerpt": sorted(json.dumps(item, sort_keys=True) for item in observed)
            == sorted(json.dumps(item, sort_keys=True) for item in expected),
            "tool_budget": result["tool_calls"] == case["expected_tool_calls"],
            "zero_provider_calls": result["provider_calls"] == 0,
            "human_review": result["human_review_required"] is True,
        }
        rows.append({
            "id": case["id"],
            "question": case["question"],
            "review_note": case["review_note"],
            "expected_status": case["expected_status"],
            "actual_status": result["status"],
            "tool_calls": result["tool_calls"],
            "provider_calls": result["provider_calls"],
            "sources": result["sources"],
            "failed_checks": [name for name, passed in checks.items() if not passed],
        })
    return {
        "suite_id": reference["suite_id"],
        "reference_sha256": hashlib.sha256(raw_reference).hexdigest(),
        "scope": SCOPE,
        "passed": sum(not row["failed_checks"] for row in rows),
        "cases": rows,
    }


def main():
    try:
        report = evaluate((ROOT / REFERENCE).read_bytes())
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps({"status": "evaluation_error", "error_type": type(error).__name__}))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] == len(report["cases"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
