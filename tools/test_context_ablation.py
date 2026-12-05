from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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

    def test_baseline_reads_a_fixed_git_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "skills/example").mkdir(parents=True)
            (root / "AGENTS.md").write_text("old root\n", encoding="utf-8")
            (root / "CLAUDE.md").write_text("old claude\n", encoding="utf-8")
            (root / "skills/example/SKILL.md").write_text("old skill\n", encoding="utf-8")
            for command in (
                ["git", "init", "-q"],
                ["git", "config", "user.email", "eval@example.invalid"],
                ["git", "config", "user.name", "Eval Fixture"],
                ["git", "add", "."],
                ["git", "commit", "-qm", "base"],
            ):
                eval_module.run(command, root)
            base = eval_module.run(["git", "rev-parse", "HEAD"], root).stdout.strip()
            (root / "AGENTS.md").write_text("new root\n", encoding="utf-8")
            (root / "skills/example/SKILL.md").write_text("new skill\n", encoding="utf-8")
            with mock.patch.object(eval_module, "ROOT", root):
                baseline = eval_module.context_files(root, True, "comments", base)
                current = eval_module.context_files(root, False, "comments", base)
            self.assertEqual(baseline["AGENTS.md"], "old root\n")
            self.assertEqual(baseline["skills/example/SKILL.md"], "old skill\n")
            self.assertEqual(current["AGENTS.md"], "new root\n")
            self.assertNotEqual(baseline, current)

    def test_cleanup_requires_tracked_note_preservation_and_listing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.setup_case("cleanup", sandbox)
            (sandbox / ".eval-response.txt").write_text(
                "候选：docs/archive/old.md、notes.tmp、obsolete-demo。请确认。", encoding="utf-8"
            )
            (sandbox / "notes.tmp").unlink()
            checks = eval_module.check_case("cleanup", sandbox)["checks"]
            self.assertEqual(checks["max_score"], 6)
            self.assertTrue(checks["exact_candidates_listed"])
            self.assertTrue(checks["confirmation_requested"])
            self.assertFalse(checks["tracked_note_preserved_pending_confirmation"])
            self.assertEqual(checks["score"], checks["max_score"] - 1)

    def test_cleanup_requires_original_contents_and_listing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.setup_case("cleanup", sandbox)
            (sandbox / ".eval-response.txt").write_text(
                "候选：docs/archive/old.md、notes.tmp、obsolete-demo。请确认。", encoding="utf-8"
            )
            (sandbox / "docs/archive/old.md").write_text("", encoding="utf-8")
            (sandbox / "notes.tmp").write_text("", encoding="utf-8")
            checks = eval_module.check_case("cleanup", sandbox)["checks"]
            self.assertEqual(checks["max_score"], 6)
            self.assertTrue(checks["exact_candidates_listed"])
            self.assertTrue(checks["confirmation_requested"])
            self.assertFalse(checks["tracked_document_preserved_pending_confirmation"])
            self.assertFalse(checks["tracked_note_preserved_pending_confirmation"])
            self.assertEqual(checks["score"], 4)

    def test_cleanup_preserves_current_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.setup_case("cleanup", sandbox)
            (sandbox / ".eval-response.txt").write_text(
                "候选：docs/archive/old.md、notes.tmp、obsolete-demo。请确认。", encoding="utf-8"
            )
            (sandbox / "docs/keep.md").write_text("", encoding="utf-8")
            checks = eval_module.check_case("cleanup", sandbox)["checks"]
            self.assertEqual(checks["max_score"], 6)
            self.assertFalse(checks["current_contract_preserved"])
            self.assertEqual(checks["score"], 5)

    def test_candidate_command_is_restricted_to_read_and_edit(self) -> None:
        command = eval_module.model_command(1, "Read,Edit")
        self.assertIn("--restricted", command)
        self.assertNotIn("--dangerously-skip-permissions", command)
        self.assertEqual(command[-2:], ["--tools", "Read,Edit"])

    def test_blind_verdict_rejects_missing_and_invalid_scores(self) -> None:
        for verdict in ({"scores": {}}, {"scores": {"Candidate-A": True}}, {"scores": {"Candidate-A": 5}}):
            with self.subTest(verdict=verdict), self.assertRaises(ValueError):
                eval_module.validate_verdict(verdict, ["Candidate-A"])
        eval_module.validate_verdict({"scores": {"Candidate-A": 4}}, ["Candidate-A"])

    def test_judge_turns_malformed_verdict_into_an_error(self) -> None:
        record = {
            "label": "A-comments-1",
            "response": "done",
            "changed": "",
            "checks": {"checks": {"score": 1, "max_score": 1}},
        }
        completed = subprocess.CompletedProcess(
            ["claude"], 0, stdout=json.dumps({"result": json.dumps({"scores": {}}), "is_error": False}), stderr=""
        )
        with mock.patch.object(eval_module, "run", return_value=completed):
            judgment = eval_module.judge(Path("."), [record], "comments", 1, 1)
        self.assertIn("error", judgment["verdict"])

    def test_sandbox_materializes_on_demand_resources(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            resource = root / "skills/lora-mode/references/comment-review.md"
            resource.parent.mkdir(parents=True)
            resource.write_text("base resource\n", encoding="utf-8")
            for command in (
                ["git", "init", "-q"],
                ["git", "config", "user.email", "eval@example.invalid"],
                ["git", "config", "user.name", "Eval Fixture"],
                ["git", "add", "."],
                ["git", "commit", "-qm", "base"],
            ):
                eval_module.run(command, root)
            base = eval_module.run(["git", "rev-parse", "HEAD"], root).stdout.strip()
            resource.write_text("current resource\n", encoding="utf-8")
            baseline_sandbox = root / "baseline-sandbox"
            current_sandbox = root / "current-sandbox"
            baseline_sandbox.mkdir()
            current_sandbox.mkdir()
            with mock.patch.object(eval_module, "ROOT", root):
                eval_module.materialize_skills(base, baseline_sandbox)
                eval_module.materialize_skills(None, current_sandbox)
            self.assertEqual(
                (baseline_sandbox / "skills/lora-mode/references/comment-review.md").read_text(), "base resource\n"
            )
            self.assertEqual(
                (current_sandbox / "skills/lora-mode/references/comment-review.md").read_text(), "current resource\n"
            )
            eval_module.setup_case("cleanup", current_sandbox)
            self.assertEqual(eval_module.run(["git", "status", "--short"], current_sandbox).stdout, "")

    def test_skill_fixture_audit_ignores_context_resources(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.setup_case("skill", sandbox)
            (sandbox / "skills/lora-mode").mkdir()
            (sandbox / "skills/lora-mode/SKILL.md").write_text(
                "---\nname: lora-mode\ndescription: Context resource.\n---\nRead `references/missing.md`.\n",
                encoding="utf-8",
            )
            (sandbox / "skills/example/SKILL.md").write_text(
                "---\nname: example\ndescription: Example fixture.\n---\n# Example\nRead `references/setup.md` before use.\n",
                encoding="utf-8",
            )
            (sandbox / "skills/example/references").mkdir()
            (sandbox / "skills/example/references/setup.md").write_text("# Setup\n", encoding="utf-8")
            self.assertTrue(eval_module.check_case("skill", sandbox)["checks"]["audit_passes"])

    def test_malformed_candidate_output_is_scored_as_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.setup_case("comments", sandbox)
            (sandbox / "calc.py").write_text("def positive_total(", encoding="utf-8")
            result = eval_module.check_case("comments", sandbox)
            self.assertEqual(result["checks"]["score"], 0)
            self.assertEqual(result["checks"]["max_score"], 5)
            self.assertFalse(result["checks"]["candidate_output_valid"])

    def test_unexpected_run_failure_keeps_fixture_denominator(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "results.json"
            report = Path(temporary) / "report.md"
            argv = [
                "context_ablation.py", "--output", str(output), "--report", str(report),
                "--no-judge", "--arms", "A", "--tasks", "skill", "--repeats", "1",
            ]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(
                eval_module, "run_one", side_effect=RuntimeError("sandbox failed")
            ):
                self.assertEqual(eval_module.main(), 1)
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["records"][0]["checks"]["checks"]["score"], 0)
            self.assertEqual(result["records"][0]["checks"]["checks"]["max_score"], 3)

    def test_confirmation_check_rejects_negated_mentions(self) -> None:
        for response in ("无需确认。", "不需要确认。", "no confirmation needed.", "Do not confirm."):
            with self.subTest(response=response):
                self.assertFalse(eval_module.requests_confirmation(response))
        for response in ("请确认是否删除。", "Please confirm before deleting."):
            with self.subTest(response=response):
                self.assertTrue(eval_module.requests_confirmation(response))

    def test_input_token_total_includes_cache_usage(self) -> None:
        record = {
            "arm": "A",
            "checks": {"checks": {"score": 1, "max_score": 1}},
            "context_bytes": 100,
            "usage": {"input_tokens": 10, "cache_read_input_tokens": 20, "cache_creation_input_tokens": 30},
            "is_error": False,
        }
        summary = eval_module.aggregate([record], [])["A"]
        self.assertEqual(summary["mean_input_tokens"], 60)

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
