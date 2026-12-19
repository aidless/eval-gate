"""Judge-version boundary assertions (see docs/JUDGE-VERSION-BOUNDARY.md).

These pin what G10-scorer does today: a declared scorer_version mismatch is REVIEW,
and a same declared version passes G10 even though arXiv:2609.34198 shows a fixed
judge can still make version-dependent errors across agent versions. The second
test documents that blind spot; it does not change verdict semantics.
"""
import unittest

from eval_gate.gate import evaluate

LAYERS = {"input_guard": "absent", "output_audit": "present",
          "attack_simulation": "absent"}


def rows(n, passes, *, prefix="i"):
    return [{"id": f"{prefix}{index}", "family": f"f{index % 5}",
             "pass": index < passes, "l1_failures": [], "naive_pass": True,
             "dimensions": {"complete": 2}} for index in range(n)]


def verdict(*, cand, base, **kwargs):
    return evaluate(candidate_rows=cand, baseline_rows=base,
                    config={"min_n": 0, "max_ci_width": 1.0, "bootstrap_iters": 200,
                            "min_pass": 0.8},
                    run_id="t", layers=LAYERS, **kwargs)


class JudgeVersionBoundaryTests(unittest.TestCase):
    def test_declared_scorer_mismatch_is_review(self):
        result = verdict(cand=rows(480, 403), base=rows(480, 427),
                         scorer_comparable=False, scorer_pair="judge-v2 vs judge-v1")
        self.assertEqual(result["verdict"], "REVIEW")
        self.assertIn("scorer_changed", result["flags"])
        gate = {g["id"]: g for g in result["gates"]}["G2-regression"]
        self.assertEqual(gate["result"], "not_comparable")

    def test_same_declared_scorer_passes_g10_despite_fixed_judge_error(self):
        # arXiv:2609.34198: a fixed judge makes version-dependent errors across agent
        # versions; G10 only compares the declared version string, so this passes.
        result = verdict(cand=rows(480, 403), base=rows(480, 427),
                         scorer_comparable=True, scorer_pair="judge-v2 vs judge-v2")
        gate = {g["id"]: g for g in result["gates"]}["G10-scorer"]
        self.assertEqual(gate["result"], "pass")
        self.assertNotIn("scorer_changed", result["flags"])


if __name__ == "__main__":
    unittest.main()
