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
SCRIPT = SKILL_DIR / "scripts" / "check.py"
SPEC = importlib.util.spec_from_file_location("doc_guard_check", SCRIPT)
assert SPEC and SPEC.loader
check = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = check
SPEC.loader.exec_module(check)

LEGACY_SPEC = importlib.util.spec_from_file_location("doc_guard_legacy", SKILL_DIR / "scripts" / "legacy_report.py")
assert LEGACY_SPEC and LEGACY_SPEC.loader
legacy = importlib.util.module_from_spec(LEGACY_SPEC)
sys.modules[LEGACY_SPEC.name] = legacy
LEGACY_SPEC.loader.exec_module(legacy)


class DocGuardTests(unittest.TestCase):
    def run_cli(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_clean_markdown_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.md"
            path.write_text("# Validation\n\nThe script checks JSON files and reports missing fields.\n", encoding="utf-8")
            result = self.run_cli(str(path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_quoted_examples_are_not_prose_linted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "guide.md"
            path.write_text(
                "# Guide\n\nThe style guide quotes \"Experts believe this approach works\" as a bad example.\n"
                "The parser rejects unknown fields.\n",
                encoding="utf-8",
            )
            result = self.run_cli(str(path), "--format", "json")
            rules = [finding["rule"] for finding in json.loads(result.stdout)["findings"]]
            self.assertNotIn("prose.en.hollow.vague_source", rules)

    def test_quoted_example_blocks_are_not_prose_linted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rules.md"
            path.write_text(
                "# Rules\n\n<!-- unslop-examples:start -->\n"
                "1. **Bad example.** Great question! We leverage a robust solution.\n"
                "<!-- unslop-examples:end -->\n\nThe script checks JSON files.\n",
                encoding="utf-8",
            )
            result = self.run_cli(str(path), "--format", "json")
            rules = [finding["rule"] for finding in json.loads(result.stdout)["findings"]]
            self.assertNotIn("prose.en.artifact.chat", rules)
            self.assertNotIn("prose.en.lexicon.cliche", rules)

    def test_ai_chatter_blocks_and_code_fences_are_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.md"
            path.write_text(
                "# Draft\n\nGreat question. The script checks JSON files.\n\n"
                "```text\nGreat question. This example is intentionally bad.\n```\n",
                encoding="utf-8",
            )
            result = self.run_cli(str(path), "--format", "json")
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            rules = [finding["rule"] for finding in payload["findings"]]
            self.assertIn("prose.en.artifact.chat", rules)
            self.assertEqual(result.stdout.count("This example is intentionally bad"), 0)

    def test_broken_local_link_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "links.md"
            path.write_text("# Links\n\nSee [the missing file](missing.md).\n", encoding="utf-8")
            result = self.run_cli(str(path))
            self.assertEqual(result.returncode, 1)
            self.assertIn("link.local", result.stdout)

    def test_indented_code_is_not_prose_linted(self) -> None:
        text = "# Example\n\n    Great question. This is code.\n"
        self.assertNotIn("Great question", check.markdown_prose(text))

    def test_inline_code_link_example_is_not_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "inline.md"
            path.write_text("# Example\n\nUse `![alt](url)` when an image has no target.\n", encoding="utf-8")
            result = self.run_cli(str(path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_json_schema_rejects_missing_case_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.json"
            path.write_text(json.dumps({"schema_version": 2, "id": "EVAL-TEST", "cases": [{"id": "R01"}]}) + "\n", encoding="utf-8")
            findings: list[check.Finding] = []
            _, items = check.check_json(path, path.read_text(encoding="utf-8"), {"schema": "eval-cases.schema.json"}, findings)
            self.assertEqual(items, [])
            self.assertTrue(any(finding.rule == "json.schema" for finding in findings))

    def test_outdated_schema_version_requires_migration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.json"
            path.write_text(json.dumps({"schema_version": 1, "cases": []}) + "\n", encoding="utf-8")
            findings: list[check.Finding] = []
            check.check_json(path, path.read_text(encoding="utf-8"), {"schema": "eval-cases.schema.json"}, findings)
            self.assertTrue(any(finding.rule == "schema.version" for finding in findings))

    def test_migration_updates_eval_cases_to_v2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "new-cases.json"
            path.write_text(json.dumps({"schema_version": 1, "cases": [{"id": "R01"}]}) + "\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SKILL_DIR / "scripts" / "migrate.py"), str(path), "--contract", "eval-cases", "--write"],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            migrated = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(migrated["schema_version"], 2)
            self.assertEqual(migrated["id"], "EVAL-NEW-CASES")
            self.assertEqual(migrated["cases"][0]["priority"], "normal")

    def test_graph_detects_duplicate_unknown_and_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("---\nid: A\ndoc_type: markdown\n---\n# A\n\nSee [[B]].\n", encoding="utf-8")
            (root / "b.md").write_text("---\nid: B\ndoc_type: markdown\n---\n# B\n\nSee [[A]] and [[MISSING]].\n", encoding="utf-8")
            (root / "duplicate.md").write_text("---\nid: A\ndoc_type: markdown\n---\n# Duplicate\n", encoding="utf-8")
            old_root = check.REPO_ROOT
            check.REPO_ROOT = root
            try:
                findings: list[check.Finding] = []
                check.check_graph([root / "a.md", root / "b.md"], findings)
            finally:
                check.REPO_ROOT = old_root
            rules = [finding.rule for finding in findings]
            self.assertIn("graph.duplicate-id", rules)
            self.assertIn("graph.unknown-reference", rules)
            self.assertIn("graph.cycle", rules)

    def test_directory_manifest_rejects_disallowed_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "docs" / "data.json"
            path.parent.mkdir()
            manifest = {
                "defaults": {"allowed_formats": ["json"], "allowed_types": ["json"]},
                "directories": [{"path": "docs", "policy": {"allowed_types": ["markdown"]}}],
            }
            old_root = check.REPO_ROOT
            check.REPO_ROOT = root
            try:
                findings: list[check.Finding] = []
                check.check_directory_policy(path, "json", {}, "{}\n", manifest, findings)
            finally:
                check.REPO_ROOT = old_root
            self.assertTrue(any(finding.rule == "manifest.type" for finding in findings))

    def test_legacy_report_groups_missing_metadata_by_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "trace-evals").mkdir()
            (root / "docs" / "prd.md").write_text("# Product\n", encoding="utf-8")
            (root / "trace-evals" / "routing-cases.json").write_text(json.dumps({"schema_version": 1, "cases": []}) + "\n", encoding="utf-8")
            old_root = legacy.check.REPO_ROOT
            legacy.check.REPO_ROOT = root
            try:
                report = legacy.collect()
            finally:
                legacy.check.REPO_ROOT = old_root
            self.assertEqual(report["total_files"], 2)
            self.assertEqual({batch["directory"] for batch in report["batches"]}, {"docs", "trace-evals"})

    def test_csv_strict_rejects_unterminated_quote(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.csv"
            text = 'case,result,summary\nR01,PASS,"unterminated\n'
            findings: list[check.Finding] = []
            check.check_csv(path, text, {}, findings)
            self.assertTrue(any(finding.rule == "csv.parse" for finding in findings))

    def test_graph_indexes_every_csv_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ids.csv").write_text("id,name\nA,Alpha\nB,Beta\n", encoding="utf-8")
            (root / "ref.md").write_text("---\nid: R\ndoc_type: markdown\n---\n# R\n\nSee [[B]].\n", encoding="utf-8")
            old_root = check.REPO_ROOT
            check.REPO_ROOT = root
            try:
                findings: list[check.Finding] = []
                check.check_graph([root / "ref.md"], findings)
            finally:
                check.REPO_ROOT = old_root
            self.assertFalse(any(finding.rule == "graph.unknown-reference" for finding in findings))

    def test_graph_reads_frontmatter_list_dependencies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("---\nid: A\ndoc_type: markdown\n---\n# A\n", encoding="utf-8")
            (root / "b.md").write_text("---\nid: B\ndoc_type: markdown\ndepends_on:\n  - A\n---\n# B\n", encoding="utf-8")
            old_root = check.REPO_ROOT
            check.REPO_ROOT = root
            try:
                findings: list[check.Finding] = []
                check.check_graph([root / "b.md"], findings)
            finally:
                check.REPO_ROOT = old_root
            self.assertFalse(any(finding.rule == "graph.unknown-reference" for finding in findings))

    def test_graph_ignores_unrelated_legacy_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("---\nid: DUP\ndoc_type: markdown\n---\n# A\n", encoding="utf-8")
            (root / "b.md").write_text("---\nid: DUP\ndoc_type: markdown\n---\n# B\n", encoding="utf-8")
            (root / "changed.md").write_text("# Changed\n", encoding="utf-8")
            old_root = check.REPO_ROOT
            check.REPO_ROOT = root
            try:
                findings: list[check.Finding] = []
                check.check_graph([root / "changed.md"], findings)
            finally:
                check.REPO_ROOT = old_root
            self.assertFalse(any(finding.rule == "graph.duplicate-id" for finding in findings))

    def test_markdown_link_titles_and_reference_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Readme\n", encoding="utf-8")
            path = root / "doc.md"
            path.write_text(
                "# Doc\n\n[README](README.md \"Documentation title\")\n\n[README][r]\n\n[r]: README.md\n",
                encoding="utf-8",
            )
            findings: list[check.Finding] = []
            check.check_markdown(path, path.read_text(encoding="utf-8"), {"checks": ["local-links"], "prose": False}, findings)
            self.assertFalse(any(finding.rule == "link.local" for finding in findings))

    def test_invalid_frontmatter_status_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.md"
            path.write_text("---\ndoc_type: markdown\nstatus: current\n---\n# Doc\n", encoding="utf-8")
            findings: list[check.Finding] = []
            check.check_markdown(path, path.read_text(encoding="utf-8"), {"prose": False}, findings)
            self.assertTrue(any(finding.rule == "frontmatter.status" for finding in findings))

    def test_graph_deletion_reports_new_dangling_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "a.md").write_text("---\nid: A\ndoc_type: markdown\n---\n# A\n", encoding="utf-8")
            (root / "b.md").write_text("---\nid: B\ndoc_type: markdown\n---\n# B\n\nSee [[A]].\n", encoding="utf-8")
            (root / "changed.md").write_text("# Changed\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "fixture"], cwd=root, check=True)
            base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            (root / "a.md").unlink()
            old_root = check.REPO_ROOT
            check.REPO_ROOT = root
            try:
                findings: list[check.Finding] = []
                check.check_graph([root / "changed.md"], findings, [root / "a.md"])
                self.assertTrue(any(finding.rule == "graph.unknown-reference" and finding.path.endswith("b.md") for finding in findings))
                subprocess.run(["git", "add", "-A"], cwd=root, check=True)
                subprocess.run(["git", "commit", "-qm", "delete"], cwd=root, check=True)
                committed_findings: list[check.Finding] = []
                check.check_graph([root / "changed.md"], committed_findings, [root / "a.md"], base_sha)
                self.assertTrue(any(finding.rule == "graph.unknown-reference" and finding.path.endswith("b.md") for finding in committed_findings))
            finally:
                check.REPO_ROOT = old_root

    def test_committed_deletion_does_not_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            path = root / "gone.md"
            path.write_text("# Gone\n", encoding="utf-8")
            subprocess.run(["git", "add", "gone.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "fixture"], cwd=root, check=True)
            path.unlink()
            old_root = check.REPO_ROOT
            old_argv = sys.argv
            check.REPO_ROOT = root
            sys.argv = ["check.py", str(path)]
            try:
                output = io.StringIO()
                with redirect_stdout(output):
                    code = check.main()
            finally:
                check.REPO_ROOT = old_root
                sys.argv = old_argv
            self.assertEqual(code, 0, output.getvalue())

    def test_csv_schema_rejects_bad_result_and_width(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.csv"
            text = "case,result,summary\nR01,MAYBE,The check ran\nR02,PASS\n"
            findings: list[check.Finding] = []
            check.check_csv(path, text, {"schema": "eval-results.schema.json"}, findings)
            rules = [finding.rule for finding in findings]
            self.assertIn("csv.schema", rules)
            self.assertIn("csv.width", rules)

    def test_technical_lists_do_not_trigger_parallel_list_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            list_path = Path(tmp) / "list.md"
            table_path = Path(tmp) / "table.md"
            list_path.write_text("# 场景\n\n- 场景：规划、实现、审查、运维、评估、交付。\n- 类型：PRD、ADR、plan、规则、评估用例。\n", encoding="utf-8")
            table_path.write_text("# 场景\n\n| 权限 | 审计 | 指标 |\n| --- | --- | --- |\n| 它会校验权限。 | 它会记录审计。 | 它会发送指标。 |\n", encoding="utf-8")
            for path in (list_path, table_path):
                result = self.run_cli(str(path), "--format", "json")
                payload = json.loads(result.stdout)
                rules = [finding["rule"] for finding in payload["findings"]]
                self.assertNotIn("prose.zh.adjacent.parallel", rules)
                self.assertNotIn("prose.zh.enumeration.dense", rules)

    def test_technical_list_exemption_covers_all_markdown_markers_and_pipe_tables(self) -> None:
        samples = {
            "asterisk.md": "* 它会校验权限。它会记录审计。它会发送指标。\n",
            "plus.md": "+ 它会校验权限。它会记录审计。它会发送指标。\n",
            "ordered.md": "1. 它会校验权限。它会记录审计。它会发送指标。\n",
            "ordered-paren.md": "1) 它会校验权限。它会记录审计。它会发送指标。\n",
            "table.md": "权限 | 审计 | 指标\n--- | --- | ---\n它会校验权限。 | 它会记录审计。 | 它会发送指标。\n",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, body in samples.items():
                path = root / name
                path.write_text(f"# 场景\n\n{body}", encoding="utf-8")
                result = self.run_cli(str(path), "--format", "json")
                rules = [finding["rule"] for finding in json.loads(result.stdout)["findings"]]
                self.assertNotIn("prose.zh.adjacent.parallel", rules, name)
                self.assertNotIn("prose.zh.enumeration.dense", rules, name)

    def test_technical_list_exemption_uses_source_line_with_paragraph_control(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            list_path = Path(tmp) / "list.md"
            paragraph_path = Path(tmp) / "paragraph.md"
            sentence = "Connector 调用、请求、响应、订阅、重连、审计、指标、追踪。"
            list_path.write_text(f"# 场景\n\n- {sentence}\n", encoding="utf-8")
            paragraph_path.write_text(f"# 场景\n\n{sentence}\n", encoding="utf-8")

            list_result = self.run_cli(str(list_path), "--format", "json")
            list_rules = [finding["rule"] for finding in json.loads(list_result.stdout)["findings"]]
            self.assertNotIn("prose.zh.enumeration.dense", list_rules)

            paragraph_result = self.run_cli(str(paragraph_path), "--format", "json")
            paragraph_rules = [finding["rule"] for finding in json.loads(paragraph_result.stdout)["findings"]]
            self.assertIn("prose.zh.enumeration.dense", paragraph_rules)

    def test_technical_list_exemption_covers_adjacent_parallel_fragments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            list_path = Path(tmp) / "list.md"
            paragraph_path = Path(tmp) / "paragraph.md"
            sentences = "它会校验权限。它会记录审计。它会发送指标。"
            list_path.write_text(f"# 场景\n\n- {sentences}\n", encoding="utf-8")
            paragraph_path.write_text(f"# 场景\n\n{sentences}\n", encoding="utf-8")

            list_result = self.run_cli(str(list_path), "--format", "json")
            list_rules = [finding["rule"] for finding in json.loads(list_result.stdout)["findings"]]
            self.assertNotIn("prose.zh.adjacent.parallel", list_rules)

            paragraph_result = self.run_cli(str(paragraph_path), "--format", "json")
            paragraph_rules = [finding["rule"] for finding in json.loads(paragraph_result.stdout)["findings"]]
            self.assertIn("prose.zh.adjacent.parallel", paragraph_rules)

    def test_prose_line_numbers_include_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "offset.md"
            path.write_text(
                "---\ndoc_type: markdown\nid: DOC-OFFSET\nowner: test\nstatus: active\n---\n"
                "# Offset\n\nGreat question. The script checks JSON files.\n",
                encoding="utf-8",
            )
            result = self.run_cli(str(path), "--format", "json")
            findings = json.loads(result.stdout)["findings"]
            prose_lines = [finding["line"] for finding in findings if finding["rule"].startswith("prose.")]
            self.assertEqual(prose_lines, [9])

    def test_unknown_frontmatter_keys_are_treated_as_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "design.md"
            path.write_text(
                "---\nversion: 3\ncolors:\n  accent: blue\ncanvas:\n  width: 1200\n"
                "description: Great question. The canvas has three colors.\n---\n# Design\n\nThe script checks JSON files.\n",
                encoding="utf-8",
            )
            result = self.run_cli(str(path), "--format", "json")
            rules = [finding["rule"] for finding in json.loads(result.stdout)["findings"]]
            self.assertIn("prose.en.artifact.chat", rules)

    def test_overlong_frontmatter_is_treated_as_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "long.md"
            tags = "\n".join(f"  - tag-{index}" for index in range(70))
            path.write_text(
                f"---\ntitle: Long metadata\ndescription: Great question. The script checks JSON files.\ntags:\n{tags}\n---\n"
                "# Long metadata\n\nThe script validates tags.\n",
                encoding="utf-8",
            )
            result = self.run_cli(str(path), "--format", "json")
            rules = [finding["rule"] for finding in json.loads(result.stdout)["findings"]]
            self.assertIn("prose.en.artifact.chat", rules)

    def test_supported_nested_frontmatter_stays_masked(self) -> None:
        text = (
            "---\nname: example\ndescription: >-\n  Great question. This is metadata.\n"
            "metadata:\n  version: 1.0.0\n---\n# Example\n\nThe script checks JSON files.\n"
        )
        values, body, prefix = check.split_frontmatter(text)
        self.assertEqual(values["name"], "example")
        self.assertEqual(values["metadata"], "")
        self.assertEqual(prefix.count("\n"), 7)
        self.assertEqual(body, "# Example\n\nThe script checks JSON files.\n")
        self.assertNotIn("Great question", check.markdown_prose(text))

    def test_project_allowlist_suppresses_exact_vocabulary_term(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".doc-guard.json").write_text('{"allowed_terms": ["Harness"]}\n', encoding="utf-8")
            path = root / "terms.md"
            path.write_text(
                "# Terms\n\nThe Harness coordinates agents. The robust service retries.\n"
                "Great question. The Harness coordinates agents again.\n",
                encoding="utf-8",
            )
            result = self.run_cli(str(path), "--format", "json", cwd=root)
            findings = json.loads(result.stdout)["findings"]
            cliches = [finding for finding in findings if finding["rule"] == "prose.en.lexicon.cliche"]
            self.assertEqual(len(cliches), 1)
            self.assertEqual(cliches[0]["evidence"], "robust")
            self.assertTrue(any(finding["rule"] == "prose.en.artifact.chat" for finding in findings))

    def test_command_line_allowlist_is_additive_and_case_sensitive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".doc-guard.json").write_text('{"allowed_terms": ["robust"]}\n', encoding="utf-8")
            path = root / "terms.md"
            path.write_text("# Terms\n\nThe Harness coordinates agents. The robust service retries. We leverage the cache.\n", encoding="utf-8")
            result = self.run_cli(str(path), "--allow-term", "Harness", "--format", "json", cwd=root)
            findings = json.loads(result.stdout)["findings"]
            cliches = [finding for finding in findings if finding["rule"] == "prose.en.lexicon.cliche"]
            self.assertEqual(len(cliches), 1)
            self.assertEqual(cliches[0]["evidence"], "leverage")

    def test_cli_reports_file_lines_location_evidence_and_suggestion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.md"
            path.write_text("# Report\n\nGreat question. The script checks JSON files.\n", encoding="utf-8")
            result = self.run_cli(str(path), "--format", "text")
            self.assertEqual(result.returncode, 1)
            self.assertIn("report.md (3 lines", result.stdout)
            self.assertIn("3:1", result.stdout)
            self.assertIn("text: Great question.", result.stdout)
            self.assertIn("source: Great question. The script checks JSON files.", result.stdout)
            self.assertIn("suggestion:", result.stdout)

    def test_json_output_includes_file_and_source_details(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.md"
            path.write_text("# Report\n\nGreat question. The script checks JSON files.\n", encoding="utf-8")
            result = self.run_cli(str(path), "--format", "json")
            payload = json.loads(result.stdout)
            finding = next(item for item in payload["findings"] if item["rule"] == "prose.en.artifact.chat")
            self.assertEqual(finding["file_lines"], 3)
            self.assertEqual(finding["line"], 3)
            self.assertEqual(finding["evidence"], "Great question.")
            self.assertEqual(finding["source_line"], "Great question. The script checks JSON files.")
            self.assertTrue(finding["suggestion"])
            self.assertEqual(payload["summary"]["files"][0]["lines"], 3)

    def test_full_mode_merges_mature_tool_findings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.md"
            path.write_text("# Clean\n\nThe script checks JSON files.\n", encoding="utf-8")
            payload = {
                "tools": {"markdownlint": {"status": "ran", "exit_code": 0}},
                "findings": [{
                    "tool": "markdownlint",
                    "path": str(path),
                    "rule": "MD001",
                    "severity": "warning",
                    "message": "Heading levels should increment one at a time",
                    "line": 1,
                    "column": 1,
                }],
            }
            completed = subprocess.CompletedProcess([], 0, json.dumps(payload), "")
            findings: list[check.Finding] = []
            with patch.object(check.subprocess, "run", return_value=completed) as run:
                tools = check.run_full_audit([path], "HEAD", True, findings)
            self.assertIn("--skip-doc-guard", run.call_args.args[0])
            self.assertIn("--strict", run.call_args.args[0])
            self.assertEqual(tools["markdownlint"]["status"], "ran")
            self.assertEqual(findings[0].tool, "markdownlint")
            self.assertEqual(findings[0].rule, "MD001")

    def test_full_audit_passes_caller_repo_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "clean.md"
            path.write_text("# Clean\n\nThe script checks JSON files.\n", encoding="utf-8")
            completed = subprocess.CompletedProcess([], 0, '{"tools": {}, "findings": []}', "")
            findings: list[check.Finding] = []
            with patch.object(check.subprocess, "run", return_value=completed) as run:
                check.run_full_audit([path], "HEAD", False, findings)
            command = run.call_args.args[0]
            self.assertIn("--repo-root", command)
            self.assertEqual(command[command.index("--repo-root") + 1], str(check.REPO_ROOT))

    def test_article_findings_keep_absolute_source_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            docs.mkdir()
            article = docs / "report.md"
            text = "# Report\n\n## Result\n\nWe tested the script.\n\n## Method\n\nWe ran it.\n\n## Evidence\n\nThe command passed.\n"
            article.write_text(text, encoding="utf-8")
            old_root = check.REPO_ROOT
            check.REPO_ROOT = root
            try:
                findings: list[check.Finding] = []
                check.run_article_audit(article, article, "report", findings)
            finally:
                check.REPO_ROOT = old_root
            self.assertTrue(findings)
            self.assertTrue(all(Path(item.path).resolve() == article.resolve() for item in findings))

    def test_article_launch_failure_becomes_a_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.md"
            path.write_text("# Report\n\nText.\n", encoding="utf-8")
            findings: list[check.Finding] = []
            with patch.object(check.subprocess, "run", side_effect=FileNotFoundError("node")):
                status = check.run_article_audit(path, path, "report", findings)
            self.assertEqual(status["status"], "skipped")
            self.assertTrue(any(item.rule == "dependency.node" and item.severity == "error" for item in findings))

    def test_article_default_source_uses_caller_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            sources = root / "sources" / "docs"
            docs.mkdir()
            sources.mkdir(parents=True)
            article = docs / "report.md"
            text = "# Report\n\n## Result\n\nWe tested the script.\n\n## Method\n\nWe ran it.\n\n## Evidence\n\nThe command passed.\n"
            article.write_text(text, encoding="utf-8")
            (sources / "report.md").write_text(text, encoding="utf-8")
            old_root = check.REPO_ROOT
            check.REPO_ROOT = root
            try:
                findings: list[check.Finding] = []
                check.run_article_audit(article, None, "report", findings)
            finally:
                check.REPO_ROOT = old_root
            self.assertFalse(any(item.rule == "source.missing" for item in findings), findings)
            heading = next(item for item in findings if item.rule == "heading.required")
            self.assertTrue(heading.suggestion)

    def test_full_audit_normalizes_reason_and_suggestion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.md"
            path.write_text("# Clean\n\nThe script checks JSON files.\n", encoding="utf-8")
            payload = {
                "tools": {"vale": {"status": "ran", "exit_code": 0}},
                "findings": [{
                    "tool": "vale",
                    "path": str(path),
                    "rule": "Google.WordList",
                    "severity": "warning",
                    "message": "Use plain words.",
                    "line": 1,
                    "column": 1,
                }],
            }
            completed = subprocess.CompletedProcess([], 0, json.dumps(payload), "")
            findings: list[check.Finding] = []
            with patch.object(check.subprocess, "run", return_value=completed):
                check.run_full_audit([path], "HEAD", False, findings)
            self.assertEqual(findings[0].reason, "Use plain words.")
            self.assertEqual(findings[0].suggestion, "Use plain words.")

    def test_article_checks_run_through_the_same_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            article = root / "report.md"
            source = root / "source.md"
            text = "# Report\n\n## Result\n\nWe tested the script.\n\n## Method\n\nWe ran it.\n\n## Evidence\n\nThe command passed.\n"
            article.write_text(text, encoding="utf-8")
            source.write_text(text, encoding="utf-8")
            result = self.run_cli(str(article), "--article-type", "report", "--source", str(source), "--format", "json")
            payload = json.loads(result.stdout)
            self.assertEqual(result.returncode, 1)
            self.assertTrue(any(item["rule"] == "heading.required" and item["tool"] == "doc-studio-articles" for item in payload["findings"]))
            self.assertIn("doc-studio-articles", payload["summary"]["tools"])

    def test_prose_columns_use_unicode_scalar_values(self) -> None:
        result = self.run_cli("--text", "😀 Great question.", "--profile", "chat", "--format", "json")
        finding = next(item for item in json.loads(result.stdout)["findings"] if item["rule"] == "prose.en.artifact.chat")
        self.assertEqual(finding["column"], 3)
        self.assertEqual(finding["range_unit"], "unicode-scalar")

    def test_inline_text_uses_profile_and_reports_lines(self) -> None:
        result = self.run_cli("--text", "Great question. The script checks JSON files.", "--profile", "chat", "--format", "json")
        self.assertEqual(result.returncode, 1)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["summary"]["files"][0]["path"], "<text>")
        self.assertEqual(payload["summary"]["files"][0]["lines"], 1)
        finding = next(item for item in payload["findings"] if item["rule"] == "prose.en.artifact.chat")
        self.assertEqual(finding["source_line"], "Great question. The script checks JSON files.")
        self.assertEqual(finding["profile"], "chat")
        self.assertIn("lora-", finding["rules_version"])

    def test_vocabulary_findings_remain_advisory_across_profiles(self) -> None:
        text = "We leverage a robust solution."
        for profile in ("technical", "article"):
            result = self.run_cli("--text", text, "--profile", profile, "--format", "json")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            finding = next(item for item in json.loads(result.stdout)["findings"] if item["rule"] == "prose.en.lexicon.cliche")
            self.assertEqual(finding["severity"], "warning")

    def test_technical_profile_disables_bureaucratic_diction(self) -> None:
        text = "该平台赋能千行百业。"
        technical = self.run_cli("--text", text, "--profile", "technical", "--format", "json")
        article = self.run_cli("--text", text, "--profile", "article", "--format", "json")
        self.assertFalse(any(item["rule"] == "prose.zh.lexicon.bureaucratic" for item in json.loads(technical.stdout)["findings"]))
        self.assertTrue(any(item["rule"] == "prose.zh.lexicon.bureaucratic" for item in json.loads(article.stdout)["findings"]))

    def test_all_vocabulary_rules_remain_advisory_across_profiles(self) -> None:
        for profile in ("chat", "technical", "article"):
            result = self.run_cli("--text", "它像一位智慧的导师，指引方向。", "--profile", profile, "--format", "json")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            finding = next(item for item in json.loads(result.stdout)["findings"] if item["rule"] == "prose.zh.metaphor.ideal_persona")
            self.assertEqual(finding["severity"], "warning")

    def test_inline_text_matches_file_markdown_masking(self) -> None:
        samples = [
            "`Great question`",
            "[Great question](https://example.com)",
            "<!-- unslop-examples:start -->\nGreat question.\n<!-- unslop-examples:end -->",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for index, text in enumerate(samples):
                path = Path(tmp) / f"sample-{index}.md"
                path.write_text(text + "\n", encoding="utf-8")
                file_result = self.run_cli(str(path), "--profile", "chat", "--format", "json")
                text_result = self.run_cli("--text", text, "--profile", "chat", "--format", "json")
                file_rules = [item["rule"] for item in json.loads(file_result.stdout)["findings"]]
                text_rules = [item["rule"] for item in json.loads(text_result.stdout)["findings"]]
                self.assertEqual(text_rules, file_rules, text)

    def test_mixed_language_findings_use_the_matching_pack_version(self) -> None:
        result = self.run_cli(
            "--text",
            "The Harness 会校验权限。它记录审计。它发送指标。",
            "--profile",
            "translation",
            "--allow-term",
            "Harness",
            "--format",
            "json",
        )
        finding = next(item for item in json.loads(result.stdout)["findings"] if item["rule"] == "prose.zh.adjacent.parallel")
        self.assertIn("zh-v1.1", finding["rules_version"])
        self.assertNotIn("en-v1.1", finding["rules_version"])

    def test_unknown_profile_fails_cleanly(self) -> None:
        result = self.run_cli("--text", "The script checks JSON files.", "--profile", "unknown", "--format", "json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown prose profile", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_invalid_allowlist_config_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".doc-guard.json").write_text('{"allowed_terms": "Harness"}\n', encoding="utf-8")
            path = root / "clean.md"
            path.write_text("# Clean\n\nThe script checks JSON files.\n", encoding="utf-8")
            result = self.run_cli(str(path), "--format", "json", cwd=root)
            self.assertEqual(result.returncode, 1)
            rules = [finding["rule"] for finding in json.loads(result.stdout)["findings"]]
            self.assertIn("config.allowlist", rules)

    def test_new_eval_cases_file_selects_schema_by_path(self) -> None:
        contracts = json.loads(check.CONTRACTS_PATH.read_text(encoding="utf-8"))
        contract_type, contract = check.select_contract(check.REPO_ROOT / "trace-evals" / "new-cases.json", "", contracts)
        self.assertEqual(contract_type, "eval-cases")
        self.assertEqual(contract["schema"], "eval-cases.schema.json")

    def test_chinese_ai_chatter_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "zh.md"
            path.write_text("# 说明\n\n希望这对你有所帮助！脚本会检查 JSON 文件并报告缺失字段。\n", encoding="utf-8")
            result = self.run_cli(str(path), "--format", "json")
            payload = json.loads(result.stdout)
            self.assertTrue(any(finding["rule"].startswith("prose.zh.") for finding in payload["findings"]))


if __name__ == "__main__":
    unittest.main()
