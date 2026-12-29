from __future__ import annotations

import hashlib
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

    def test_upstream_packs_match_pinned_hashes(self) -> None:
        packs = benchmark.ROOT / "skills/doc-guard/assets/ai-style"
        expected = {
            "en.json": "b63f9c027fd8bd59f7d1152fcd308d052edb734ce4688003fe7c566707f2f6e1",
            "zh.json": "6616e05af6263fd023806377db4241d0fa23c6e0fb5517569eb99bc7df70af51",
        }
        for name, digest in expected.items():
            self.assertEqual(hashlib.sha256((packs / name).read_bytes()).hexdigest(), digest)

    def test_profiles_reference_known_rules(self) -> None:
        profiles = benchmark.guard.load_profiles()
        known = set()
        for name in ("en", "zh", "local-en", "local-zh"):
            pack = benchmark.guard.PROFILES_PATH.with_name(f"{name}.json")
            known.update(rule["id"] for rule in json.loads(pack.read_text(encoding="utf-8"))["rules"])
        used = set(profiles["default_severity_overrides"])
        for profile in profiles["profiles"].values():
            used.update(profile.get("disabled_rules", []))
            used.update(profile.get("severity_overrides", {}))
        self.assertFalse(used - known)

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

    def test_synthetic_holdout_matches_frozen_manifest(self) -> None:
        directory = benchmark.ROOT / "trace-evals" / "ai-tone" / "synthetic"
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        holdout_hash = hashlib.sha256((directory / "holdout.json").read_bytes()).hexdigest()
        self.assertEqual(holdout_hash, manifest["holdout"]["sha256"])
        self.assertEqual(holdout_hash, "a054e2ddbe279f4e77cd962590eb5d7f7813ce622a59513b0f5a3135636e336e")
        self.assertEqual(len(json.loads((directory / "dev.json").read_text(encoding="utf-8"))["cases"]), 300)
        self.assertEqual(len(json.loads((directory / "holdout.json").read_text(encoding="utf-8"))["cases"]), 200)

    def test_public_holdout_manifest_has_unique_hashed_sources(self) -> None:
        manifest = json.loads((benchmark.ROOT / "trace-evals" / "ai-tone" / "public-holdout-manifest.json").read_text(encoding="utf-8"))
        documents = manifest["documents"]
        self.assertEqual(len(documents), 8)
        self.assertEqual(len({item["id"] for item in documents}), 8)
        self.assertEqual(len({item["source_sha256"] for item in documents}), 8)
        self.assertTrue(all(len(item["source_sha256"]) == 64 for item in documents))

    def test_adversarial_corpus_passes_current_engine(self) -> None:
        corpus = json.loads((benchmark.ROOT / "trace-evals" / "ai-tone" / "adversarial.json").read_text(encoding="utf-8"))
        report, passed = benchmark.evaluate(corpus)
        self.assertTrue(passed, report)

    def test_breakdown_reports_each_profile_and_language(self) -> None:
        report, passed = benchmark.evaluate(self.corpus, breakdown=True)
        self.assertTrue(passed, report)
        self.assertEqual(set(report["breakdown"]["profile"]), {case["profile"] for case in self.corpus["cases"]})
        self.assertEqual(set(report["breakdown"]["language"]), {case["language"] for case in self.corpus["cases"]})
        self.assertIn("precision_95_wilson", report["metrics"])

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
