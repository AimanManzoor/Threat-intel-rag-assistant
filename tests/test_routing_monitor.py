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
        events = page.session_state["route_history"]
        self.assertEqual(len(events), 1)
        self.assertEqual(len(events[0]["original_ids"]), 2)
        self.assertAlmostEqual(summarize(events)["precision_at_3_change"], 1/3)
