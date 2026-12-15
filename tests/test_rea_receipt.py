import json
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from eval.rea_dashboard import example
from src.rea_receipt import MAX_BYTES, inspect_export


class ReceiptTests(unittest.TestCase):
    def test_examples(self):
        for name, expected in [("Matching counts", "framed"), ("Filtered page", "review"),
                               ("Interrupted", "blocked")]:
            self.assertEqual(inspect_export(example(name), 0)["status"], expected)

    def test_exit_status(self):
        raw = example("Matching counts")
        self.assertEqual(inspect_export(raw)["status"], "review")
        self.assertEqual(inspect_export(raw, 1)["status"], "blocked")

    def test_bad_records(self):
        raw = example("Matching counts")
        for data in [raw + b'\n{}', raw.split(b'\n', 1)[1], b'\xff', b'x' * (MAX_BYTES + 1),
                     b'{"$rea":"jsonl/v1","type":"error"}\n' + raw,
                     raw.replace(b'"emitted": 2', b'"emitted": true'),
                     raw.replace(b'"source": 2', b'"source": 2, "source": 2')]:
            self.assertEqual(inspect_export(data, 0)["status"], "blocked")

    def test_nested_marker_and_no_content_disclosure(self):
        raw = example("Matching counts").replace(b'{"record": 1}', b'{"data":{"$rea":"private"}}')
        result = inspect_export(raw, 0)
        self.assertEqual(result["status"], "framed")
        self.assertNotIn("private", json.dumps(result))

    def test_dashboard(self):
        page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=15)
        page.session_state["workspace"] = "REA evidence check"
        page.run()
        self.assertTrue(page.success)
        page.radio[1].set_value("Filtered page").run()
        self.assertTrue(page.warning)
        page.radio[1].set_value("Interrupted").run()
        self.assertTrue(page.error)
        self.assertFalse(page.selectbox)
        self.assertFalse(page.exception)
