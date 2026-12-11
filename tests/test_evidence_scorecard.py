import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from eval.evaluate_evidence_quality import REFERENCE, evaluate
from src.evidence_question import run_question

ROOT = Path(__file__).resolve().parents[1]


class EvidenceScorecardTests(unittest.TestCase):
    def test_reference_matches_sources_and_withholds_out_of_scope_claims(self):
        report = evaluate((ROOT / REFERENCE).read_bytes(), root=ROOT)
        self.assertEqual(report["passed"], 3)
        mentions, broader_claim, missing_cve = report["cases"]
        self.assertEqual(len(mentions["sources"]), 1)
        self.assertEqual(broader_claim["actual_status"], "clarification_required")
        self.assertEqual(broader_claim["tool_calls"], 0)
        self.assertEqual(missing_cve["actual_status"], "no_matches")
        self.assertTrue(all(row["provider_calls"] == 0 for row in report["cases"]))

    def test_wrong_excerpt_fails_even_if_source_and_line_match(self):
        def changed_excerpt(question, *, root):
            result = run_question(question, root=root)
            for source in result["sources"]:
                source["excerpt"] = "Different excerpt from the same source."
            return result

        report = evaluate((ROOT / REFERENCE).read_bytes(), root=ROOT, runner=changed_excerpt)
        self.assertEqual(report["passed"], 2)
        self.assertEqual(report["cases"][0]["failed_checks"], ["source_and_excerpt"])

    def test_scorecard_shows_paired_statuses_and_download(self):
        page = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15)
        page.session_state["workspace"] = "Evidence graph (offline)"
        page.run()
        page.button(key="run_evidence_quality").click().run()
        self.assertFalse(page.exception)
        self.assertIn("3/3", [metric.value for metric in page.metric])
        self.assertIn("clarification_required", list(page.dataframe[0].value["Actual"]))
        self.assertTrue(page.get("download_button"))
