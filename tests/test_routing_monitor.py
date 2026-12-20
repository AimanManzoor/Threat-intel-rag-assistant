import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from eval.routing_monitor import record, summarize


class MonitorTests(unittest.TestCase):
    def test_bounded_metadata_and_failures(self):
        event = dict(case="Backup review", task="Find a phrase", route="keyword",
                     provider_attempts=0, selected_ids=[], keyword="private")
        history = []
        for i in range(101):
            history = record(history, event, i)
        self.assertEqual(len(history), 100)
        self.assertNotIn("private", str(history))
        stats = summarize(history)
        self.assertEqual(stats["median_ms"], 50.5)
        self.assertIsNone(stats["failure_rate"])
        self.assertEqual(stats["eligible"], 0)
        event.update(task="Find completed reviews", provider_attempts=1,
                     route="abstain", provider_status="invalid_response")
        stats = summarize(record([], event, 10))
        self.assertEqual(stats["failure_rate"], 1)
        self.assertEqual(stats["abstention_rate"], 1)
        self.assertIsNone(stats["precision_at_3_change"])

    def test_review_flow(self):
        page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=15)
        page.session_state["workspace"] = "Review routing"
        page.run()
        page.selectbox[0].select("Backup review").run()
        page.button[0].click().run()
        page.radio[0].set_value("Routing monitor").run()
        self.assertFalse(page.exception)
        page.radio[1].set_value("Correct").run()
        page.multiselect[0].set_value([1, 3, 6]).run()
        page.button[0].click().run()
        self.assertFalse(page.exception)
        self.assertIn("What changed in this shortlist?", [s.value for s in page.subheader])
        events = page.session_state["route_history"]
        self.assertEqual(len(events), 1)
        self.assertEqual(len(events[0]["original_ids"]), 2)
        self.assertAlmostEqual(summarize(events)["precision_at_3_change"], 1/3)

    def test_reorder_preserves_precision_and_moves_first_hit(self):
        from eval.routing_monitor import review_impact
        event = dict(case="Backup review", task="Find completed reviews",
                     original_ids=[2, 5, 1], review=dict(decision="Correct", ids=[1, 5, 2]))
        result = review_impact(event)
        self.assertEqual(result["precision_change"], 0)
        self.assertEqual(result["rr_before"], 1/3)
        self.assertEqual(result["rr_after"], 1)
        self.assertEqual(result["relevant_removed"], [])
        event["review"]["ids"] = [3, 5, 2]
        self.assertEqual(review_impact(event)["relevant_added"], [3])
        self.assertEqual(review_impact(event)["relevant_removed"], [1])

    def test_offsetting_changes_and_unscored_reviews(self):
        history = []
        for before, decision, after in [([], "Correct", [1]), ([1], "Correct", []),
                                        ([3], "Escalate", None), ([2], None, None)]:
            history = record(history, dict(case="Backup review", task="Find completed reviews",
                             route="keyword", provider_attempts=0, selected_ids=before), 1)
            if decision:
                history[-1]["review"] = dict(decision=decision, ids=after)
        result = summarize(history)
        self.assertEqual(result["coverage_changes"], {"higher": 1, "lower": 1})
        self.assertEqual(result["precision_at_3_change"], 0)
        self.assertEqual(result["mrr_at_3_before"], 0.5)
        self.assertEqual(result["mrr_at_3_after"], 0.5)
        self.assertIsNone(summarize(history[2:])["mrr_at_3_after"])
