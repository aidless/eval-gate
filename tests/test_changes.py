import json
import tempfile
import unittest
from pathlib import Path

from eval_gate.changes import changes


class PairedChanges(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = Path(tmp.name)
        (self.run_dir / "evidence").mkdir()
        self.write([("a", True), ("b", False)], "baseline_")

    def write(self, pairs, prefix=""):
        path = self.run_dir / "evidence" / (prefix + "per_item.jsonl")
        path.write_text("".join(json.dumps({"id": k, "pass": v}) + "\n"
                                for k, v in pairs), encoding="utf-8")

    def test_equal_score_can_hide_a_regression(self):
        self.write([("b", True), ("a", False)])
        result = changes(self.run_dir)
        self.assertEqual(result["regressed_ids"], ["a"])
        self.assertEqual(result["recovered_ids"], ["b"])
        self.assertEqual(result["paired"], 2)

    def test_reject_incomparable_data(self):
        for pairs in ([], [("a", True)], [("a", True), ("a", False)],
                      [("a", "false"), ("b", True)], [("a", True), ("c", False)]):
            self.write(pairs)
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                changes(self.run_dir)
