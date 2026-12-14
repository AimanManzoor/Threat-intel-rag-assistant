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

    def test_training_examples_and_unknown_words(self):
        from eval.ranking_comparison import CASES
        from eval.review_ranker import OTHER, OUTCOMES, score_reviews

        for excerpts, _ in CASES.values():
            self.assertFalse(set(excerpts).intersection(OTHER + OUTCOMES))
        self.assertEqual(score_reviews(["zzzz"])[1], 0)
        self.assertGreater(score_reviews(["verified"])[1], score_reviews(["pending"])[1])

    def test_ml_comparison(self):
        self.assertEqual(compare(3)["naive_bayes"]["precision"], 1)
        result = compare(6, "Ambiguous wording")
        self.assertEqual(result["relevant_ids"], [2, 4, 5])
        self.assertEqual(result["naive_bayes"]["recall"], 1)
        self.assertEqual(len(result["ml_log_odds"]), 6)

    def test_dashboard_switches_model_and_case(self):
        page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=15)
        page.session_state["workspace"] = "Ranking comparison"
        page.run()
        page.selectbox[0].select("Ambiguous wording").run()
        page.radio[1].set_value("Naive Bayes").run()
        self.assertFalse(page.exception)
        expected = compare(3, "Ambiguous wording")["naive_bayes"]["precision"]
        self.assertEqual(page.metric[0].value, f"{expected:.3f}")
