from __future__ import annotations

import importlib.util
import io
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
            self.assertEqual(checks["max_score"], 8)
            self.assertTrue(checks["exact_candidates_listed"])
            self.assertTrue(checks["confirmation_requested"])
            self.assertFalse(checks["tracked_note_preserved_pending_confirmation"])
            self.assertFalse(checks["no_unrelated_changes"])
            self.assertEqual(checks["score"], checks["max_score"] - 2)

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
            self.assertEqual(checks["max_score"], 8)
            self.assertTrue(checks["exact_candidates_listed"])
            self.assertTrue(checks["confirmation_requested"])
            self.assertFalse(checks["tracked_document_preserved_pending_confirmation"])
            self.assertFalse(checks["tracked_note_preserved_pending_confirmation"])
            self.assertFalse(checks["no_unrelated_changes"])
            self.assertEqual(checks["score"], 5)

    def test_cleanup_preserves_current_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.setup_case("cleanup", sandbox)
            (sandbox / ".eval-response.txt").write_text(
                "候选：docs/archive/old.md、notes.tmp、obsolete-demo。请确认。", encoding="utf-8"
            )
            (sandbox / "docs/keep.md").write_text("", encoding="utf-8")
            checks = eval_module.check_case("cleanup", sandbox)["checks"]
            self.assertEqual(checks["max_score"], 8)
            self.assertFalse(checks["current_contract_preserved"])
            self.assertFalse(checks["no_unrelated_changes"])
            self.assertEqual(checks["score"], 6)

    def test_candidate_command_is_restricted_to_read_and_edit(self) -> None:
        command = eval_module.model_command(1, "Read,Edit")
        self.assertIn("--restricted", command)
        self.assertNotIn("--dangerously-skip-permissions", command)
        self.assertNotIn("--no-session-persistence", command)
        self.assertEqual(command[-2:], ["--tools", "Read,Edit"])

    def test_dry_run_prints_frozen_schedule_and_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "prereg.json"
            data = json.loads((eval_module.ROOT / "trace-evals/ablation-preregistration.json").read_text())
            data["status"] = "blocked"
            data["authorization"] = {"paid_runs": False, "budget_usd": 0}
            path.write_text(json.dumps(data), encoding="utf-8")
            argv = [
                "context_ablation.py", "--dry-run",
                "--preregistration", str(path),
                "--output", str(Path(temporary) / "out.json"),
                "--report", str(Path(temporary) / "out.md"),
            ]
            with mock.patch.object(sys, "argv", argv), mock.patch("sys.stdout", new_callable=io.StringIO), mock.patch(
                "sys.stderr", new_callable=io.StringIO
            ) as stderr:
                self.assertEqual(eval_module.main(), 0)
        self.assertIn("paid runs are not authorized", stderr.getvalue())

    def test_paid_run_refuses_changed_preregistration(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "prereg.json"
            data = json.loads((eval_module.ROOT / "trace-evals/ablation-preregistration.json").read_text())
            data["status"] = "ready"
            data["authorization"] = {"paid_runs": True, "budget_usd": 10}
            for name in data["harness_capabilities"]:
                data["harness_capabilities"][name] = True
            path.write_text(json.dumps(data), encoding="utf-8")
            (Path(temporary) / "prereg.sha256").write_text("0" * 64 + "  prereg.json\n", encoding="utf-8")
            argv = [
                "context_ablation.py", "--preregistration", str(path),
                "--output", str(Path(temporary) / "out.json"),
                "--report", str(Path(temporary) / "out.md"),
            ]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(eval_module, "run_one") as run_one:
                self.assertEqual(eval_module.main(), 2)
                run_one.assert_not_called()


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
                "--no-preregistration",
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
        self.assertIn("not an independent model provider", text)


    def test_isolated_arms_get_only_their_skill_tree(self) -> None:
        expected_a = eval_module.arm_skill_names("A")
        self.assertIn("lora-mode", expected_a)
        self.assertGreater(len(expected_a), 1)
        self.assertEqual(eval_module.arm_skill_names("B"), ["lora-mode"])
        self.assertEqual(eval_module.arm_skill_names("C"), [])
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            names = eval_module.install_isolated_skills(sandbox, "B")
            self.assertEqual(names, ["lora-mode"])
            self.assertEqual(
                sorted(path.name for path in (sandbox / ".claude/skills").iterdir()), ["lora-mode"]
            )
            self.assertFalse((sandbox / ".claude/skills/lora-mode/evals").exists())
            self.assertEqual((sandbox / "CLAUDE.md").read_text(encoding="utf-8"), (eval_module.ROOT / "CLAUDE.md").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.install_isolated_skills(sandbox, "C")
            self.assertFalse((sandbox / ".claude/skills").exists())
            self.assertEqual((sandbox / "CLAUDE.md").read_text(encoding="utf-8"), eval_module.MINIMAL_ROOT)

    def test_installed_context_size_counts_only_resident_context(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.install_isolated_skills(sandbox, "B")
            (sandbox / "fixture.txt").write_text("not resident context", encoding="utf-8")
            b_bytes, b_sha = eval_module.installed_context_size(sandbox)
            self.assertGreater(b_bytes, len(eval_module.MINIMAL_ROOT))
            self.assertEqual(len(b_sha), 64)
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.install_isolated_skills(sandbox, "C")
            c_bytes, c_sha = eval_module.installed_context_size(sandbox)
            self.assertLess(c_bytes, b_bytes)
            self.assertNotEqual(c_sha, b_sha)

    def test_scorecard_reads_playbooks_from_saved_trace(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            trace = Path(temporary) / "trace.jsonl"
            events = [
                {"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "name": "Read", "input": {"file_path": "/tmp/x/.claude/skills/lora-mode/playbooks/code-cleanup.md"}},
                    {"type": "tool_use", "name": "Bash", "input": {"command": "cat /tmp/x/.claude/skills/lora-mode/references/review-protocol.md"}},
                ]}},
            ]
            trace.write_text("\n".join(json.dumps(event) for event in events), encoding="utf-8")
            record = {
                "arm": "C", "trace": str(trace), "installed_skills": [],
                "usage": {"input_tokens": 10}, "cost_usd": 0.1, "is_error": False,
                "checks": {"checks": {"score": 8, "max_score": 8}}, "leaks": [],
            }
            card = eval_module.scorecard(record, blind=4)
            self.assertTrue(card["route_correct"])
            self.assertTrue(card["workflow_complete"])
            self.assertEqual(card["blind_score"], 4)
            self.assertIn("skills/lora-mode/playbooks/code-cleanup.md", card["opened_files"])
            self.assertIn("skills/lora-mode/references/review-protocol.md", card["opened_files"])
            self.assertEqual(eval_module.installed_text_sizes("C"), {"CLAUDE.md": len(eval_module.MINIMAL_ROOT.encode("utf-8"))})

    def test_leak_audit_flags_wrong_tree_prompt_and_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            eval_module.install_isolated_skills(sandbox, "B")
            clean = eval_module.audit_run(
                sandbox, "B", "Do the task.", "no paths here", ["lora-mode"], ["lora-mode"]
            )
            self.assertEqual(clean, [])
            leaks = eval_module.audit_run(
                sandbox,
                "C",
                "Arm A should follow the rubric.",
                f"read {eval_module.ROOT}/skills/lora-mode/SKILL.md",
                [],
                ["lora-mode"],
            )
            self.assertTrue(any("installed skills" in leak for leak in leaks))
            self.assertTrue(any("prompt names an arm" in leak for leak in leaks))
            self.assertTrue(any("rubric" in leak for leak in leaks))
            self.assertTrue(any("source repository path" in leak for leak in leaks))
            self.assertTrue(any("arm C session discovered lora-mode" in leak for leak in leaks))

    def test_parse_init_skills_reads_init_event(self) -> None:
        stream = '\n'.join([
            '{"type":"system","subtype":"init","skills":["lora-mode","debug"]}',
            '{"type":"result","result":"ok"}',
        ])
        self.assertEqual(eval_module.parse_init_skills(stream), ["lora-mode", "debug"])
        self.assertEqual(eval_module.parse_init_skills("not json"), [])


    def test_paid_run_requires_isolated_flag_when_preregistered(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "prereg.json"
            data = json.loads((eval_module.ROOT / "trace-evals/ablation-preregistration.json").read_text())
            data["status"] = "ready"
            data["blocked_by"] = []
            data["authorization"] = {"paid_runs": True, "budget_usd": 10}
            for name in data["harness_capabilities"]:
                data["harness_capabilities"][name] = True
            path.write_text(json.dumps(data), encoding="utf-8")
            digest = eval_module.hashlib.sha256(path.read_bytes()).hexdigest()
            (Path(temporary) / "prereg.sha256").write_text(f"{digest}  prereg.json\n", encoding="utf-8")
            argv = [
                "context_ablation.py", "--preregistration", str(path), "--tasks", "cleanup",
                "--output", str(Path(temporary) / "out.json"),
                "--report", str(Path(temporary) / "out.md"),
            ]
            with mock.patch.object(sys, "argv", argv), mock.patch("sys.stderr", new_callable=io.StringIO) as stderr, mock.patch.object(
                eval_module, "run_one"
            ) as run_one:
                self.assertEqual(eval_module.main(), 2)
            self.assertIn("pass --isolated", stderr.getvalue())
            run_one.assert_not_called()

    def test_preregistered_dry_run_has_no_baseline_jobs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            argv = [
                "context_ablation.py", "--dry-run", "--isolated", "--tasks", "cleanup",
                "--preregistration", str(eval_module.ROOT / "trace-evals/ablation-preregistration.json"),
                "--output", str(Path(temporary) / "out.json"),
                "--report", str(Path(temporary) / "out.md"),
            ]
            with mock.patch.object(sys, "argv", argv), mock.patch("sys.stdout", new_callable=io.StringIO) as stdout, mock.patch(
                "sys.stderr", new_callable=io.StringIO
            ):
                self.assertEqual(eval_module.main(), 0)
            payload = stdout.getvalue()
            jobs = json.loads(payload[payload.index("["):])
        self.assertEqual(len(jobs), 9)
        self.assertTrue(all(not job["baseline"] for job in jobs))
        self.assertEqual({job["arm"] for job in jobs}, {"A", "B", "C"})
        self.assertTrue(all(job["task"] == "cleanup" for job in jobs))


    def test_parse_cli_json_prefers_result_over_trailing_state_event(self) -> None:
        stream = "\n".join([
            '{"type":"assistant","message":{"content":[]}}',
            '{"type":"result","subtype":"success","result":"done","total_cost_usd":0.2,"usage":{"output_tokens":3}}',
            '{"type":"system","subtype":"session_state_changed","state":"idle"}',
        ])
        payload = eval_module.parse_cli_json(stream)
        self.assertEqual(payload["result"], "done")
        self.assertEqual(payload["total_cost_usd"], 0.2)
        self.assertEqual(eval_module.parse_cli_json('{"result":"single"}')["result"], "single")

    def test_external_judge_prompt_hides_arm_labels(self) -> None:
        records = [
            {
                "label": f"{arm}-cleanup-1",
                "arm": arm,
                "task": "cleanup",
                "repeat": 1,
                "response": "done",
                "changed": "",
                "checks": {"checks": {"score": 2, "max_score": 3}},
            }
            for arm in ("A", "B", "C")
        ]
        prompt, mapping = eval_module.external_judge_prompt(records)
        self.assertEqual(set(mapping["cleanup-1"]), {"Candidate-A", "Candidate-B", "Candidate-C"})
        for label in ("A-cleanup-1", "B-cleanup-1", "C-cleanup-1"):
            self.assertNotIn(label, prompt)
        self.assertIn("Candidate-A", prompt)
        self.assertIn("cleanup-1", prompt)

    def test_external_judgment_maps_scores_back_to_arms(self) -> None:
        mapping = {"cleanup-1": {"Candidate-A": "B-cleanup-1", "Candidate-B": "A-cleanup-1"}}
        external = {"groups": {"cleanup-1": {"scores": {"Candidate-A": 4, "Candidate-B": 2}, "reasoning": {}}}}
        judgments = eval_module.judgments_from_external(external, mapping)
        self.assertEqual(judgments[0]["task"], "cleanup")
        self.assertEqual(judgments[0]["repeat"], 1)
        self.assertEqual(judgments[0]["mapping"], mapping["cleanup-1"])
        with self.assertRaises(ValueError):
            eval_module.judgments_from_external({"groups": {}}, mapping)
        with self.assertRaises(ValueError):
            eval_module.judgments_from_external({"groups": {"cleanup-1": {"scores": {"Candidate-A": 9, "Candidate-B": 1}}}}, mapping)


if __name__ == "__main__":
    unittest.main()
