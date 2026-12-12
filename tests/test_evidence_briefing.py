import json
import unittest
from unittest.mock import Mock

from src.evidence_briefing import MAX_INPUT_CHARS, rank_evidence


def lookup():
    return {
        "status": "completed",
        "cve_id": "CVE-2099-1234",
        "receipt": {"artifact_sha256": "a" * 64, "truncated": False},
        "sources": [
            {"report_title": "Synthetic report A", "excerpt": "CVE-2099-1234 appeared in the inventory.",
             "source_file": "a.md", "source_location": "line 10"},
            {"report_title": "Synthetic report B", "excerpt": "CVE-2099-1234 appeared in a test environment.",
             "source_file": "b.md", "source_location": "line 12"},
        ],
    }


class EvidenceBriefingTests(unittest.TestCase):
    def test_ranked_ids_map_to_original_sources(self):
        report = lookup()
        generate = Mock(return_value='{"selected_ids":[2,1]}')
        result = rank_evidence(report, generate)
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["provider_attempts"], 1)
        self.assertEqual(result["artifact_sha256"], "a" * 64)
        self.assertTrue(result["human_review_required"])
        self.assertEqual(result["selected_sources"], [
            {"lookup_position": 2, **report["sources"][1]},
            {"lookup_position": 1, **report["sources"][0]},
        ])
        generate.assert_called_once_with({
            "cve_id": report["cve_id"],
            "candidates": [{"id": i, "excerpt": item["excerpt"]}
                           for i, item in enumerate(report["sources"], 1)],
        })

    def test_empty_and_failed_lookups_skip_provider(self):
        for status in ("no_matches", "verification_failed"):
            with self.subTest(status=status):
                generate = Mock()
                result = rank_evidence({**lookup(), "status": status, "sources": []}, generate)
                self.assertEqual(result["status"], "no_evidence")
                self.assertEqual(result["provider_attempts"], 0)
                generate.assert_not_called()

    def test_single_source_skips_provider(self):
        report = lookup()
        report["sources"].pop()
        generate = Mock()
        result = rank_evidence(report, generate)
        self.assertEqual(result["status"], "too_few_candidates")
        self.assertEqual(result["provider_attempts"], 0)
        generate.assert_not_called()

    def test_abstention_preserves_original_lookup(self):
        report = lookup()
        result = rank_evidence(report, Mock(return_value='{"selected_ids":[]}'))
        self.assertEqual(result["status"], "abstained")
        self.assertEqual(result["selected_sources"], [])
        self.assertEqual(report, lookup())

    def test_rejects_responses_outside_output_contract(self):
        for reply in (
            '{"selected_ids":[3]}', '{"selected_ids":[1,1]}', '{"selected_ids":[true]}',
            '{"selected_ids":[1], "action":"review"}',
            '{"selected_ids":[1], "selected_ids":[2]}',
            '{"selected_ids":[[1]]}', 'A natural-language claim', None,
        ):
            with self.subTest(reply=reply):
                result = rank_evidence(lookup(), Mock(return_value=reply))
                self.assertEqual(result["status"], "invalid_response")
                self.assertEqual(result["selected_sources"], [])

    def test_provider_failure_is_contained_without_retry(self):
        generate = Mock(side_effect=TimeoutError("private provider diagnostic"))
        result = rank_evidence(lookup(), generate)
        self.assertEqual(result["status"], "provider_unavailable")
        self.assertEqual(result["provider_attempts"], 1)
        self.assertNotIn("private", str(result))
        generate.assert_called_once()

    def test_context_budget_and_selection_scope(self):
        report = lookup()
        report["sources"] = [
            {**report["sources"][0], "excerpt": "a" * MAX_INPUT_CHARS},
            *report["sources"] * 6,
        ]
        generate = Mock(return_value='{"selected_ids":[1]}')
        result = rank_evidence(report, generate)
        self.assertEqual(result["submitted_source_ids"], list(range(2, 10)))
        self.assertLessEqual(len(json.dumps(generate.call_args.args[0])), MAX_INPUT_CHARS)
        self.assertEqual(result["status"], "invalid_response")
