"""归因表：原因映射是硬规则，必须逐类钉住（变异扫描曾 0/3 全漏）。"""
from eval_gate.attribution import _cause, render_attribution

VERDICT = {
    "run_id": "r1", "verdict": "FAIL", "severity": "blocker",
    "primary_metric": {"value": 0.5, "ci95": [0.3, 0.7], "n": 10},
    "baseline": {"value": 0.9},
    "delta": {"value": -0.4, "ci95": [-0.5, -0.3]},
    "metrics": {"naive_pass_rate": 0.9, "deception_gap": 0.1},
    "gates": [{"id": "G1", "rule": "x", "observed": 1, "result": "pass"}],
}


def _rows(passed: bool) -> list[dict]:
    return [{"id": "i1", "family": "f", "pass": passed}]


def test_cause_classes():
    assert _cause(["prompts/a.md"], False, set(), set())[0] == "prompt"
    assert _cause([], True, set(), set())[0] == "tool-definition"
    assert _cause([], False, {"m2"}, {"m1"})[0] == "model"
    assert _cause(["evals/dataset/x.jsonl"], False, set(), set())[0] == "dataset"
    assert _cause([], False, set(), set())[0] == "unknown"


def test_render_marks_regression_and_cause():
    out = render_attribution(candidate_rows=_rows(False), baseline_rows=_rows(True),
                             verdict=VERDICT, changed_files=["prompts/a.md"])
    assert "| `i1` |" in out
    assert "| prompt |" in out
    assert "原因证据：prompts 变更" in out


def test_render_no_regression():
    out = render_attribution(candidate_rows=_rows(True), baseline_rows=_rows(True),
                             verdict=VERDICT)
    assert "无 PASS→FAIL 回退项。" in out
