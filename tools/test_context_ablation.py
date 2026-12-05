from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
SPEC = importlib.util.spec_from_file_location("context_ablation", TOOLS / "context_ablation.py")
eval_module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = eval_module
SPEC.loader.exec_module(eval_module)


class ContextAblationTests(unittest.TestCase):
    def test_parses_json_after_gateway_warning(self) -> None:
        payload = eval_module.parse_cli_json('gateway warning\n{"result": "OK", "is_error": false}\n')
        self.assertEqual(payload["result"], "OK")

    def test_fixture_checks_have_summary_scores(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.setup_case("skill", sandbox)
            result = eval_module.check_case("skill", sandbox)
            self.assertEqual(result["checks"]["score"], 0)
            self.assertEqual(result["checks"]["max_score"], 3)
            self.assertIn("audit", result["details"])

    def test_aggregate_reads_nested_scores(self) -> None:
        record = {
            "arm": "C",
            "checks": {"checks": {"score": 2, "max_score": 3}},
            "context_bytes": 100,
            "usage": {},
            "is_error": False,
        }
        judgments = [{
            "mapping": {"Candidate-A": "C-comments-1", "Candidate-B": "A-comments-1"},
            "verdict": {"scores": {"Candidate-A": 4, "Candidate-B": 2}},
        }]
        summary = eval_module.aggregate([record], judgments)["C"]
        self.assertEqual(summary["automated_score"], "2/3")
        self.assertEqual(summary["blind_scores"], [4])
        self.assertEqual(summary["mean_blind_score"], 4)

    def test_aggregate_reads_baseline_blind_scores(self) -> None:
        record = {
            "arm": "baseline",
            "checks": {"checks": {"score": 4, "max_score": 4}},
            "context_bytes": 100,
            "usage": {},
            "is_error": False,
        }
        judgments = [{
            "mapping": {"Candidate-A": "base-cleanup-1"},
            "verdict": {"scores": {"Candidate-A": 3}},
        }]
        summary = eval_module.aggregate([record], judgments)["baseline"]
        self.assertEqual(summary["blind_scores"], [3])
        self.assertEqual(summary["mean_blind_score"], 3)

    def test_report_uses_observed_model_and_marks_limits(self) -> None:
        record = {
            "label": "A-comments-1",
            "arm": "A",
            "task": "comments",
            "repeat": 1,
            "checks": {"checks": {"score": 1, "max_score": 1, "example_check": True}},
            "context_bytes": 100,
            "usage": {},
            "is_error": False,
            "model": {"test-provider/test-model": {}},
        }
        with tempfile.TemporaryDirectory() as temporary:
            report = Path(temporary) / "report.md"
            eval_module.write_report(report, [record], [])
            text = report.read_text(encoding="utf-8")
        self.assertIn("test-provider/test-model", text)
        self.assertIn("not a significance test", text)
        self.assertIn("not an independent provider", text)


if __name__ == "__main__":
    unittest.main()
