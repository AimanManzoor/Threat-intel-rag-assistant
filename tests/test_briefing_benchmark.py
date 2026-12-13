import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from eval.briefing_benchmark import evaluate


class BriefingBenchmarkTests(unittest.TestCase):
    def test_order_and_precision(self):
        result = evaluate([4, 2, 6])
        self.assertEqual(result["original_order"], {"precision_at_3": 1/3, "first_relevant_rank": 2})
        self.assertEqual(result["selection"], {"precision_at_3": 1, "first_relevant_rank": 1})
        self.assertEqual(evaluate([1, 3, 5])["selection"]["precision_at_3"], 0)
        self.assertEqual(evaluate([3, 4])["selection"]["first_relevant_rank"], 2)
        self.assertEqual(evaluate([4])["selection"]["precision_at_3"], 1/3)

    def test_abstention_and_invalid_selections(self):
        self.assertEqual(evaluate([])["status"], "abstained")
        for ids in ([2, 2], [7], [1, 2, 3, 4]):
            result = evaluate(ids)
            self.assertEqual(result["status"], "invalid_response")
            self.assertIsNone(result["selection"]["first_relevant_rank"])

    def test_dashboard_exercise(self):
        page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=15)
        page.session_state["workspace"] = "Evidence graph (offline)"
        page.run()
        page.multiselect(key="briefing_lab_ids").set_value([4, 2, 6])
        next(item for item in page.button if item.label == "Score my selection").click().run()
        self.assertFalse(page.exception)
        self.assertTrue(any("Precision@3 100.0%" in item.value for item in page.markdown))
