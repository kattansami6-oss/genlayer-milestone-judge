"""Offline tests for MilestoneJudge.

The GenLayer runtime is not available in plain CPython, so these tests
(1) extract and execute the pure normalize_judgement function from the
contract source, and (2) assert the contract keeps its safety invariants.
On-chain behaviour is covered by the Studio scenarios in docs/TESTING.md.

Run: python -m unittest discover -s tests -v
"""

import ast
import json
import pathlib
import unittest

CONTRACT = pathlib.Path(__file__).resolve().parents[1] / "contracts" / "milestone_judge.py"
SOURCE = CONTRACT.read_text(encoding="utf-8")


def load_normalize():
    tree = ast.parse(SOURCE)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "normalize_judgement":
            module = ast.Module(body=[node], type_ignores=[])
            namespace = {"json": json, "VERDICTS": ("APPROVED", "NEEDS_REVISION", "REJECTED")}
            exec(compile(module, str(CONTRACT), "exec"), namespace)
            return namespace["normalize_judgement"]
    raise AssertionError("normalize_judgement not found")


normalize = load_normalize()


class NormalizeJudgementTests(unittest.TestCase):
    def test_approved_at_pass_score(self):
        result = normalize({"score": 80, "verdict": "APPROVED", "rationale": "ok"}, 80)
        self.assertEqual(result["verdict"], "APPROVED")
        self.assertEqual(result["score"], 80)

    def test_approved_below_pass_score_is_downgraded(self):
        result = normalize({"score": 79, "verdict": "APPROVED", "rationale": "x"}, 80)
        self.assertEqual(result["verdict"], "NEEDS_REVISION")

    def test_rejected_above_pass_score_is_downgraded(self):
        result = normalize({"score": 95, "verdict": "REJECTED", "rationale": "x"}, 80)
        self.assertEqual(result["verdict"], "NEEDS_REVISION")

    def test_score_is_clamped(self):
        self.assertEqual(normalize({"score": 250}, 80)["score"], 100)
        self.assertEqual(normalize({"score": -5}, 80)["score"], 0)

    def test_garbage_input_is_safe(self):
        for raw in (None, "not json", 42, [], {"score": "high"}):
            result = normalize(raw, 80)
            self.assertIn(result["verdict"], ("APPROVED", "NEEDS_REVISION", "REJECTED"))
            self.assertTrue(0 <= result["score"] <= 100)
            self.assertTrue(result["rationale"])

    def test_json_string_input(self):
        result = normalize('{"score": 10, "verdict": "REJECTED", "rationale": "no"}', 80)
        self.assertEqual(result["verdict"], "REJECTED")

    def test_rationale_is_truncated(self):
        result = normalize({"score": 1, "rationale": "a" * 900}, 80)
        self.assertLessEqual(len(result["rationale"]), 500)


class ContractInvariantTests(unittest.TestCase):
    def test_public_methods_exist(self):
        for name in (
            "create_milestone",
            "submit_evidence",
            "judge_milestone",
            "cancel_milestone",
            "get_milestone_json",
            "get_reputation",
            "get_stats_json",
        ):
            self.assertIn("def " + name, SOURCE)

    def test_validator_agreement_is_required(self):
        self.assertIn("run_nondet_unsafe", SOURCE)
        self.assertIn("SCORE_TOLERANCE", SOURCE)
        self.assertIn("gl.vm.Return", SOURCE)

    def test_evidence_is_treated_as_untrusted(self):
        self.assertIn("untrusted data", SOURCE)
        self.assertIn("<evidence_page>", SOURCE)

    def test_no_fund_custody(self):
        self.assertNotIn("emit_transfer", SOURCE)
        self.assertNotIn("gl.public.write.payable", SOURCE)

    def test_appeal_is_limited_to_once(self):
        self.assertIn("appeal already used", SOURCE)


if __name__ == "__main__":
    unittest.main()
