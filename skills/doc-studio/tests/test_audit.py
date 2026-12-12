from __future__ import annotations

import importlib.util
import subprocess
import tempfile
import unittest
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

    def test_finding_has_stable_shape(self) -> None:
        item = audit.finding("vale", Path("a.md"), "Google.WordList", "warning", "Use plain words", 3, 4)
        self.assertEqual(item["tool"], "vale")
        self.assertEqual(item["line"], 3)
        self.assertEqual(item["column"], 4)


if __name__ == "__main__":
    unittest.main()
