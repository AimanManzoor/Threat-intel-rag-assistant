import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from eval.ranking_comparison import compare, keyword_scores, metrics


class RankingComparisonTests(unittest.TestCase):
    def test_all_orders_and_review_depth(self):
        result = compare(3)
        self.assertEqual(result["orders"], 720)
        self.assertEqual(result["original"]["precision"], 0.5)
        self.assertEqual(result["keyword"]["precision"], 1)
        self.assertEqual(compare(6)["original"]["recall"], 1)
        self.assertEqual(compare(6)["keyword"]["precision"], 0.5)
        with self.assertRaises(ValueError):
            compare(0)

    def test_rank_cutoff_and_distinct_words(self):
        self.assertEqual(metrics([1, 2], 1)["reciprocal_rank"], 0)
        self.assertEqual(metrics([1, 2], 2)["reciprocal_rank"], 0.5)
        self.assertEqual(keyword_scores(["Found, found.", "unmatched"]), {1: 1, 2: 0})

    def test_dashboard_review_depth(self):
        page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=15)
        page.session_state["workspace"] = "Ranking comparison"
        page.run()
        self.assertEqual(page.metric[0].label, "Precision@3")
        page.slider[0].set_value(6).run()
        self.assertFalse(page.exception)
        self.assertEqual(page.metric[0].value, "0.500")
