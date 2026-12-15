import os
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest

from eval.review_benchmark import CASES
from src.review_router import route_review

ACCESS = CASES["Access review"][0]
BACKUP = CASES["Backup review"][0]


class RouterTests(unittest.TestCase):
    def test_local_routes_skip_generation_even_with_permission(self):
        generate = Mock()
        options = dict(call_budget=1, generate=generate)
        self.assertEqual(route_review(ACCESS, keyword="CONFIRMED", **options)["selected_ids"], [1])
        self.assertEqual(route_review(ACCESS, **options)["route"], "naive_bayes")
        self.assertEqual(route_review(["pending"], **options)["route"], "abstain")
        self.assertEqual(route_review([], **options)["route"], "abstain")
        generate.assert_not_called()

    def test_budget_and_fallback(self):
        generate = Mock()
        local = route_review(BACKUP, generate=generate)
        generate.assert_not_called()
        self.assertEqual(local["route"], "local_review")
        self.assertEqual(len(local["selected_ids"]), 2)
        with self.assertRaises(ValueError):
            route_review(BACKUP, call_budget=2)
        for response in [TimeoutError(), '{"selected_ids":[99]}']:
            generate = Mock(side_effect=[response])
            result = route_review(BACKUP, call_budget=1, generate=generate)
            self.assertEqual(result["selected_ids"], local["selected_ids"])
            self.assertEqual(result["provider_attempts"], 1)
            generate.assert_called_once()

    def test_tied_cutoff_and_explicit_abstention(self):
        self.assertEqual(route_review(["verified verified"] * 4)["selected_ids"], [])
        result = route_review(BACKUP, call_budget=1, generate=lambda _: '{"selected_ids":[]}')
        self.assertEqual(result["route"], "abstain")
        self.assertEqual(result["selected_ids"], [])

    def test_generation_uses_only_candidate_ids_and_text(self):
        generate = Mock(return_value='{"selected_ids":[6,3,1]}')
        result = route_review(BACKUP, call_budget=1, generate=generate)
        self.assertEqual(result["route"], "llm")
        self.assertEqual(result["selected_ids"], [6, 3, 1])
        generate.assert_called_once_with([{"id": i, "excerpt": text}
                                          for i, text in enumerate(BACKUP, 1)])

    @patch.dict(os.environ, {"THREAT_ENABLE_REVIEW_ROUTER": "true",
                             "ANTHROPIC_MODEL": "mock", "ANTHROPIC_API_KEY": "test"})
    @patch("eval.router_dashboard.generate_review", return_value='{"selected_ids":[1]}')
    def test_paid_ui_requires_click_and_does_not_repeat(self, generate):
        page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=15)
        page.session_state["workspace"] = "Review routing"
        page.run()
        page.selectbox[0].select("Backup review").run()
        page.button[0].click().run()
        page.checkbox[0].check().run()
        generate.assert_not_called()
        page.button[0].click().run()
        page.run()
        self.assertFalse(page.exception)
        generate.assert_called_once()
        self.assertEqual(page.session_state["routing_result"][1]["route"], "llm")
