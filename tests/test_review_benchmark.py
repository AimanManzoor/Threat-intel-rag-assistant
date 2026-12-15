import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest

from eval.review_benchmark import CASES, benchmark, live_generator
from eval.review_ranker import OTHER, OUTCOMES


class ReviewBenchmarkTests(unittest.TestCase):
    def test_offline_scope(self):
        rows = benchmark()
        self.assertEqual(len(rows), 6)
        for texts, labels in CASES.values():
            self.assertFalse(set(texts).intersection(OTHER + OUTCOMES))
            self.assertEqual(len(labels), 3)
        self.assertEqual(sum(row["provider_attempts"] for row in rows), 0)
        self.assertTrue(all(row["estimated_api_usd"] == 0 for row in rows))

    def test_invalid_and_failed_calls_stay_in_results(self):
        generate = Mock(side_effect=['{"selected_ids":[9]}', TimeoutError(), '{"selected_ids":[]}'])
        rows = [row for row in benchmark(generate) if row["method"] == "LLM"]
        self.assertEqual([row["status"] for row in rows],
                         ["invalid_response", "provider_unavailable", "abstained"])
        self.assertTrue(all(row["precision"] == 0 for row in rows))
        self.assertIsNone(rows[1]["estimated_api_usd"])
        self.assertEqual(generate.call_count, 3)
        for item in generate.call_args.args[0]:
            self.assertEqual(set(item), {"id", "excerpt"})

    @patch("anthropic.Anthropic")
    def test_cost_and_selection(self, client):
        client.return_value.messages.create.return_value = SimpleNamespace(
            usage=SimpleNamespace(input_tokens=100, output_tokens=10), stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text='{"selected_ids":[2,4,5]}')])
        rows = benchmark(live_generator("mock", 2, 5))
        self.assertEqual(rows[2]["precision"], 1)
        self.assertAlmostEqual(rows[2]["estimated_api_usd"], 0.00025)
        client.assert_called_once_with(max_retries=0, timeout=15)

    def test_dashboard(self):
        page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=15)
        page.session_state["workspace"] = "Ranking comparison"
        page.run()
        next(item for item in page.button if item.label == "Run offline benchmark").click().run()
        self.assertFalse(page.exception)
        self.assertEqual(len(page.session_state["review_benchmark"]), 6)
