from datetime import date
import unittest
from streamlit.testing.v1 import AppTest
from src.evidence_reliability import compare, evaluate_evidence


class ReliabilityTests(unittest.TestCase):
    def test_boundary(self):
        for day, expected in [("2026-01-01", False), ("2025-12-31", True),
                              ("2026-04-02", True), ("invalid", True)]:
            result = evaluate_evidence("A", "Text", day, as_of=date(2026, 4, 1))
            self.assertEqual(result["human_review_required"], expected)

    def test_scope_and_quality_precede_conflict(self):
        a = dict(source="A", scope="Q1", excerpt="Pass", position="Affirms", published="2026-01-01")
        b = dict(a, source="B", excerpt="Fail", position="Denies")
        for changes, expected in [({}, "POTENTIAL_CONFLICT"), (dict(position="Affirms"), "LABELS_AGREE"),
                                  (dict(scope="Q2"), "NEEDS_REVIEW"), (dict(source="a"), "NEEDS_REVIEW"),
                                  (dict(excerpt=" "), "NEEDS_REVIEW"), (dict(position="Unclear"), "NEEDS_REVIEW")]:
            self.assertEqual(compare([a, dict(b, **changes)], date(2026, 1, 2), 90)["status"], expected)

    def test_dashboard(self):
        app = AppTest.from_file("app.py", default_timeout=20)
        app.session_state["workspace"] = "Evidence reliability"
        app.run()
        self.assertFalse(app.exception)
        self.assertIn("POTENTIAL_CONFLICT", [m.value for m in app.markdown])
        app.text_input(key="scope_1").set_value("Q2").run()
        self.assertIn("NEEDS_REVIEW", [m.value for m in app.markdown])
