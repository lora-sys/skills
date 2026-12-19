from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("ai_tone_benchmark", TOOLS / "ai_tone_benchmark.py")
assert SPEC and SPEC.loader
benchmark = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(benchmark)


class AiToneBenchmarkTests(unittest.TestCase):
    def setUp(self) -> None:
        self.corpus = json.loads(benchmark.CORPUS.read_text(encoding="utf-8"))

    def test_corpus_has_unique_ids_and_valid_thresholds(self) -> None:
        ids = [case["id"] for case in self.corpus["cases"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 50)
        for case in self.corpus["cases"]:
            if case["kind"] == "seeded":
                self.assertTrue(case.get("expected_spans"), case["id"])
        pair_ids = {case["pair_id"] for case in self.corpus["cases"] if "pair_id" in case}
        for pair_id in pair_ids:
            kinds = {case["kind"] for case in self.corpus["cases"] if case.get("pair_id") == pair_id}
            self.assertEqual(kinds, {"clean", "seeded"}, pair_id)
        self.assertEqual(self.corpus["thresholds"]["preservation_pass_rate"], 1.0)

    def test_curated_corpus_passes_current_engine(self) -> None:
        report, passed = benchmark.evaluate(self.corpus)
        self.assertTrue(passed, report)
        self.assertEqual(report["metrics"]["false_positive_rate"], 0.0)
        self.assertEqual(report["metrics"]["precision"], 1.0)
        self.assertEqual(report["metrics"]["span_overlap_recall"], 1.0)
        self.assertEqual(report["metrics"]["preservation_pass_rate"], 1.0)
        self.assertEqual(report["rule_smoke"]["pass_rate"], 1.0)

    def test_missed_rules_fail_the_benchmark(self) -> None:
        def empty_result(case: dict) -> dict:
            return {"id": case["id"], "issues": [], "fixed_text": None}

        with patch.object(benchmark, "run_case", side_effect=empty_result):
            report, passed = benchmark.evaluate(self.corpus)
        self.assertFalse(passed)
        self.assertEqual(report["metrics"]["seeded_case_recall"], 0.0)

    def test_duplicate_expected_rule_findings_reduce_precision(self) -> None:
        corpus = {
            "thresholds": {
                "seeded_case_recall": 0.9,
                "expected_rule_recall": 0.85,
                "min_precision": 0.9,
                "min_span_overlap_recall": 0.85,
                "clean_pass_rate": 0.9,
                "max_false_positive_rate": 0.1,
                "preservation_pass_rate": 1.0,
                "rule_smoke_pass_rate": 1.0,
            },
            "cases": [{
                "id": "duplicate",
                "profile": "chat",
                "language": "en",
                "kind": "seeded",
                "text": "Great question. Great question.",
                "expected": ["en.artifact.chat"],
                "expected_spans": {"en.artifact.chat": "Great question."},
            }],
        }

        def duplicate_result(case: dict) -> dict:
            return {"id": case["id"], "issues": [
                {"rule": "en.artifact.chat", "text": "Great question."},
                {"rule": "en.artifact.chat", "text": "Great question."},
            ], "fixed_text": None}

        with patch.object(benchmark, "run_case", side_effect=duplicate_result), patch.object(benchmark, "run_rule_smoke", return_value={"pass_rate": 1.0, "failures": []}):
            report, passed = benchmark.evaluate(corpus)
        self.assertFalse(passed)
        self.assertEqual(report["metrics"]["precision"], 0.5)

    def test_preservation_loss_fails_the_benchmark(self) -> None:
        def lossy_result(case: dict) -> dict:
            return {"id": case["id"], "issues": [], "fixed_text": ""}

        with patch.object(benchmark, "run_case", side_effect=lossy_result):
            report, passed = benchmark.evaluate(self.corpus)
        self.assertFalse(passed)
        self.assertEqual(report["metrics"]["preservation_pass_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
