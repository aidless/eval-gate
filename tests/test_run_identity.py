"""run.json 必须自带身份三件套：harness_version / thinking_budget / split。

消费方（eval-verdict-rules）缺任一字段就判 NOT_ASSESSED；写入端不写，
真实 run 全部被拒。默认值必须来自事实（本仓版本、离线评分、数据集文件名），
不许编语义标签——语义 split 由调用方用 --split 显式给出。
"""

import json
import pathlib
import tempfile
import unittest

from eval_gate.contract import validate_instance
from eval_gate.runner import run_gate

HERE = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = HERE / "eval_gate" / "demo_data"


def _run(out_dir, **kwargs):
    scenario_dir = FIXTURES / "scenarios" / "p1_pass"
    return run_gate(
        dataset_path=FIXTURES / "dataset.jsonl",
        predictions_path=scenario_dir / "predictions.jsonl",
        baseline_predictions_path=scenario_dir / "baseline_predictions.jsonl",
        out_dir=out_dir,
        config={"bootstrap_iters": 200},
        run_id="identity-test",
        **kwargs,
    )


class RunIdentityTests(unittest.TestCase):
    def test_run_json_carries_identity_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "run"
            _run(out)
            meta = json.loads((out / "run.json").read_text(encoding="utf-8"))
            self.assertTrue(meta["harness_version"].startswith("eval-gate/"))
            self.assertEqual(meta["thinking_budget"], "n/a-offline")
            self.assertEqual(meta["split"], "dataset.jsonl")
            self.assertEqual(validate_instance(meta, "run.schema.json"), [])

    def test_explicit_identity_values_win_over_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "run"
            _run(out, harness_version="eval-gate/9.9.9", thinking_budget="max", split="dev")
            meta = json.loads((out / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["harness_version"], "eval-gate/9.9.9")
            self.assertEqual(meta["thinking_budget"], "max")
            self.assertEqual(meta["split"], "dev")


if __name__ == "__main__":
    unittest.main()
