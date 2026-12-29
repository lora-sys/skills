from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import audit_tools
from check import Finding, add


class AuditTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def run_full(self, *paths: str, expected: int = 1) -> list[dict]:
        proc = subprocess.run([sys.executable, str(SKILL / "scripts/check.py"), "--full", "--strict", "--format", "json", *paths],
                              cwd=self.root, text=True, capture_output=True)
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        findings = json.loads(proc.stdout)["findings"]
        self.assertFalse([item for item in findings if item["rule"].startswith("tool.")], findings)
        return findings

    def test_full_markdown_reports_caller_paths_and_source_lines(self) -> None:
        path = self.root / "draft.md"
        path.write_text("# Sample\n\n### Broken\n\n[Missing](no.md)\n", encoding="utf-8")
        findings = self.run_full(path.name)
        self.assertTrue(all(Path(item["path"]) == path for item in findings))
        self.assertIn("lychee", {item["tool"] for item in findings})
        heading = next(item for item in findings if item["tool"] == "markdownlint")
        self.assertTrue(heading["rule"].startswith("MD001"))
        self.assertEqual((heading["line"], heading["source_line"]), (3, "### Broken"))

    def test_full_schema_validation_uses_project_paths_and_leaves_no_files(self) -> None:
        directory = self.root / "trace-evals"
        directory.mkdir()
        (directory / "results.csv").write_text("case,result,summary\nR01,MAYBE,Unexpected value\n", encoding="utf-8")
        (directory / "cases.json").write_text('{"schema_version": 2}\n', encoding="utf-8")
        before = set(self.root.rglob("*"))
        findings = self.run_full("trace-evals")
        self.assertEqual(set(self.root.rglob("*")), before)
        self.assertIn("check-jsonschema", {item["tool"] for item in findings})
        error = next(item for item in findings if item["tool"] == "frictionless")
        self.assertEqual((error["line"], error["column"]), (2, 2))
        self.assertIn("MAYBE", error["message"])

    def test_table_matches_columns_by_name_and_requires_mandatory_headers(self) -> None:
        directory = self.root / "trace-evals"
        directory.mkdir()
        path = directory / "results.csv"
        path.write_text("result,summary,case\nPASS,Complete,R01\n", encoding="utf-8")
        self.assertEqual(self.run_full(str(path), expected=0), [])
        path.write_text("case,summary\nR01,Complete\n", encoding="utf-8")
        self.assertTrue(any("Missing required column: result" in f["message"] for f in self.run_full(str(path))))

    def test_missing_and_broken_tools_are_distinct(self) -> None:
        path = self.root / "sample.md"
        findings: list[Finding] = []
        with patch.object(shutil, "which", return_value=None):
            tools = audit_tools.audit(self.root, [path], {}, False, partial(add, findings))
            self.assertEqual(tools["markdownlint"]["status"], "skipped")
            self.assertEqual(findings, [])
            audit_tools.audit(self.root, [path], {}, True, partial(add, findings))
            self.assertEqual({item.tool for item in findings if item.rule == "tool.missing"}, {"markdownlint", "vale", "lychee"})
        findings.clear()
        schemas = {self.root / "cases.json": SKILL / "schemas/eval-cases.schema.json"}
        with patch.object(subprocess, "run", side_effect=OSError("cannot start")):
            tools = audit_tools.audit(self.root, [path], schemas, True, partial(add, findings))
        self.assertEqual(tools["check-jsonschema"]["status"], "failed")
        self.assertEqual({item.rule for item in findings}, {"tool.failed"})

    def test_warnings_preserve_suggestions_and_do_not_block(self) -> None:
        issue = {"Check": "Google.WordList", "Severity": "warning", "Message": "Use plain words.", "Line": 4, "Span": [2, 5]}
        results = [subprocess.CompletedProcess([], 0, output, "") for output in ("", json.dumps({"draft.md": [issue]}), "{}")]
        findings: list[Finding] = []
        with patch.object(subprocess, "run", side_effect=results):
            audit_tools.audit(self.root, [self.root / "draft.md"], {}, True, partial(add, findings))
        self.assertEqual(len(findings), 1)
        item = findings[0]
        self.assertEqual((item.tool, item.line, item.column, item.severity), ("vale", 4, 2, "warning"))
        self.assertEqual(item.suggestion, "Use plain words.")
