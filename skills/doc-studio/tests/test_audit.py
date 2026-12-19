from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SKILL_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("doc_studio_audit", SKILL_DIR / "scripts" / "audit.py")
assert SPEC and SPEC.loader
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class AuditTests(unittest.TestCase):
    def test_expand_finds_markdown_json_and_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("# A\n", encoding="utf-8")
            (root / "b.json").write_text("{}\n", encoding="utf-8")
            (root / "c.csv").write_text("a,b\n1,2\n", encoding="utf-8")
            (root / "d.py").write_text("pass\n", encoding="utf-8")
            self.assertEqual({path.suffix for path in audit.expand([str(root)])}, {".md", ".json", ".csv"})

    def test_markdownlint_parses_findings_from_stderr(self) -> None:
        completed = subprocess.CompletedProcess([], 1, "", "../../README.md:9:4 error MD019/no-multiple-space-atx Multiple spaces after hash\n")
        with patch.object(audit, "run", return_value=completed), patch.object(audit, "MARKDOWN_BIN") as binary:
            binary.exists.return_value = True
            findings, status = audit.markdownlint([Path("README.md")])
        self.assertEqual(status["exit_code"], 1)
        self.assertEqual(findings[0]["rule"], "MD019/no-multiple-space-atx")
        self.assertEqual(findings[0]["severity"], "error")
        self.assertEqual(findings[0]["line"], 9)

    def test_standards_map_and_vale_pack_are_present(self) -> None:
        self.assertTrue((SKILL_DIR / "references/standards-map.md").is_file())
        config = (SKILL_DIR / "vale.ini").read_text(encoding="utf-8")
        self.assertIn("Microsoft", config)
        self.assertIn("proselint", config)
        self.assertIn("ai-tells", config)

    def test_malformed_json_becomes_a_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text("{broken\n", encoding="utf-8")
            findings, _ = audit.json_schema([path])
            self.assertEqual(findings[0]["rule"], "json-parse")
            self.assertEqual(findings[0]["severity"], "error")

    def test_csv_adapter_validates_trace_eval_results(self) -> None:
        root = audit.REPO_ROOT
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", dir=root / "trace-evals", delete=False, encoding="utf-8") as handle:
            handle.write("case,result,summary\nR01,PASS,The check ran\n")
            path = Path(handle.name)
        try:
            findings, status = audit.csv_schema([path])
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(status["status"], "ran")
        self.assertEqual(findings, [])

    def test_csv_adapter_rejects_missing_required_column(self) -> None:
        root = audit.REPO_ROOT
        with tempfile.TemporaryDirectory(dir=root / "trace-evals") as tmp:
            path = Path(tmp) / "results.csv"
            path.write_text("case,summary\nR01,The check ran\n", encoding="utf-8")
            findings, status = audit.csv_schema([path])
        self.assertEqual(status["status"], "ran")
        self.assertTrue(any(item["rule"] == "table-schema" for item in findings))

    def test_strict_mode_fails_when_a_tool_is_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.md"
            path.write_text("# Doc\n\nText.\n", encoding="utf-8")
            output = io.StringIO()
            with patch.object(audit, "doc_guard", return_value=([], {"exit_code": 0})), \
                 patch.object(audit, "markdownlint", return_value=([], {"status": "skipped", "reason": "missing"})), \
                 patch.object(audit, "vale", return_value=([], {"status": "skipped", "reason": "missing"})), \
                 patch.object(audit, "lychee", return_value=([], {"status": "skipped", "reason": "missing"})), \
                 patch.object(sys, "argv", ["audit.py", str(path), "--strict", "--format", "json"]), \
                 redirect_stdout(output):
                status = audit.main()
            self.assertEqual(status, 1)
            payload = json.loads(output.getvalue())
            self.assertTrue(any(item["rule"] == "tool.missing" for item in payload["findings"]))

    def test_deleted_paths_reach_only_doc_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            deleted = Path(tmp) / "deleted.md"
            seen: dict[str, list[Path]] = {}

            def capture(name: str, paths: list[Path]) -> tuple[list, dict]:
                seen[name] = paths
                return [], {"status": "ran"}

            output = io.StringIO()
            with patch.object(audit, "doc_guard", side_effect=lambda paths, base_sha: capture("doc-guard", paths)), \
                 patch.object(audit, "markdownlint", side_effect=lambda paths: capture("markdownlint", paths)), \
                 patch.object(audit, "vale", side_effect=lambda paths: capture("vale", paths)), \
                 patch.object(audit, "lychee", side_effect=lambda paths: capture("lychee", paths)), \
                 patch.object(sys, "argv", ["audit.py", str(deleted), "--format", "json"]), \
                 redirect_stdout(output):
                status = audit.main()
        self.assertEqual(status, 0)
        self.assertEqual(seen["doc-guard"], [deleted.resolve()])
        self.assertEqual(seen.get("markdownlint", []), [])
        self.assertEqual(seen.get("vale", []), [])
        self.assertEqual(seen.get("lychee", []), [])

    def test_skip_doc_guard_uses_the_callers_findings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.md"
            path.write_text("# Doc\n\nText.\n", encoding="utf-8")
            output = io.StringIO()
            with patch.object(audit, "doc_guard") as doc_guard, \
                 patch.object(audit, "markdownlint", return_value=([], {"status": "ran"})), \
                 patch.object(audit, "vale", return_value=([], {"status": "ran"})), \
                 patch.object(audit, "lychee", return_value=([], {"status": "ran"})), \
                 patch.object(sys, "argv", ["audit.py", str(path), "--skip-doc-guard", "--format", "json"]), \
                 redirect_stdout(output):
                status = audit.main()
            self.assertEqual(status, 0)
            doc_guard.assert_not_called()
            payload = json.loads(output.getvalue())
            self.assertNotIn("doc-guard", payload["tools"])

    def test_repo_root_option_controls_adapter_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "results.csv"
            path.write_text("id,result\nR01,PASS\n", encoding="utf-8")
            observed: list[Path] = []

            def csv_schema(paths: list[Path]) -> tuple[list[dict], dict]:
                observed.append(audit.REPO_ROOT)
                return [], {"status": "ran"}

            output = io.StringIO()
            old_root = audit.REPO_ROOT
            old_guard_root = audit.guard.REPO_ROOT
            with patch.object(audit, "csv_schema", side_effect=csv_schema), \
                 patch.object(sys, "argv", ["audit.py", str(path), "--repo-root", str(root), "--skip-doc-guard", "--format", "json"]), \
                 redirect_stdout(output):
                status = audit.main()
            audit.REPO_ROOT = old_root
            audit.guard.REPO_ROOT = old_guard_root
            self.assertEqual(status, 0)
            self.assertEqual(observed, [root.resolve()])

    def test_csv_schema_uses_caller_root_for_temporary_storage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "results.csv"
            path.write_text("case,result,summary\nR01,PASS,The check ran\n", encoding="utf-8")
            completed = subprocess.CompletedProcess([], 0, "", "")
            old_root = audit.REPO_ROOT
            audit.REPO_ROOT = root
            try:
                with patch.object(audit.importlib.util, "find_spec", return_value=object()), \
                     patch.object(audit.guard, "select_contract", return_value=("eval-results", {"schema": "eval-results.schema.json"})), \
                     patch.object(audit, "run", return_value=completed) as run:
                    findings, status = audit.csv_schema([path])
            finally:
                audit.REPO_ROOT = old_root
            self.assertEqual(findings, [])
            self.assertEqual(status["status"], "ran")
            command = run.call_args.args[0]
            schema_arg = command[command.index("--schema") + 1]
            self.assertFalse(Path(schema_arg).is_absolute())
            self.assertTrue(schema_arg.startswith(".doc-guard-"))
            self.assertFalse((root / "trace-evals").exists())

    def test_markdownlint_failure_without_findings_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = root / "markdownlint"
            binary.write_text("", encoding="utf-8")
            path = root / "doc.md"
            path.write_text("# Doc\n\nText.\n", encoding="utf-8")
            completed = subprocess.CompletedProcess([], 127, "", "node: command not found")
            with patch.object(audit, "MARKDOWN_BIN", binary), patch.object(audit, "run", return_value=completed):
                findings, status = audit.markdownlint([path])
            self.assertEqual(status["status"], "failed")
            self.assertEqual(status["exit_code"], 127)
            self.assertTrue(any(item["rule"] == "process" and item["severity"] == "error" for item in findings))

    def test_strict_mode_blocks_failed_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.md"
            path.write_text("# Doc\n\nText.\n", encoding="utf-8")
            failed = audit.finding("markdownlint", path, "process", "error", "Tool exited 127")
            output = io.StringIO()
            with patch.object(audit, "markdownlint", return_value=([failed], {"status": "failed", "exit_code": 127})), \
                 patch.object(audit, "vale", return_value=([], {"status": "ran"})), \
                 patch.object(audit, "lychee", return_value=([], {"status": "ran"})), \
                 patch.object(sys, "argv", ["audit.py", str(path), "--skip-doc-guard", "--strict", "--format", "json"]), \
                 redirect_stdout(output):
                status = audit.main()
            self.assertEqual(status, 1)
            rules = [item["rule"] for item in json.loads(output.getvalue())["findings"]]
            self.assertIn("tool.failed", rules)

    def test_repo_root_reaches_guard_and_relative_inputs_from_neutral_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            caller = root / "caller"
            neutral = root / "neutral"
            (caller / "trace-evals").mkdir(parents=True)
            neutral.mkdir()
            path = caller / "trace-evals" / "results.csv"
            path.write_text("case,result,summary\nR01,MAYBE,The check ran\n", encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(SKILL_DIR / "scripts" / "audit.py"), "trace-evals/results.csv", "--repo-root", str(caller), "--skip-doc-guard", "--format", "json"],
                cwd=neutral,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
            findings = json.loads(completed.stdout)["findings"]
            self.assertTrue(any(item["rule"] == "table-schema" for item in findings), findings)
            self.assertTrue(all(Path(item["path"]).resolve() == path.resolve() for item in findings), findings)

    def test_finding_has_stable_shape(self) -> None:
        item = audit.finding("vale", Path("a.md"), "Google.WordList", "warning", "Use plain words", 3, 4)
        self.assertEqual(item["tool"], "vale")
        self.assertEqual(item["line"], 3)
        self.assertEqual(item["column"], 4)


if __name__ == "__main__":
    unittest.main()
