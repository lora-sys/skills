from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("doc_guard_baseline", TOOLS / "doc_guard_baseline.py")
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


class DocGuardBaselineFilterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.doc = self.root / "doc.md"
        self.doc.write_text("same\noriginal\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "doc.md"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=self.root, check=True)
        self.doc.write_text("same\nsame\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def finding(self, line: int) -> dict[str, object]:
        return {
            "path": str(self.doc),
            "rule": "rule",
            "severity": "error",
            "message": "finding",
            "line": line,
            "column": None,
            "tool": "tool",
        }

    def payload(self, line: int) -> dict[str, object]:
        finding = self.finding(line)
        return {
            "summary": {
                "fail_on": "error",
                "files": [{"path": "doc.md", "lines": 2, "findings": 1, "failures": 1}],
                "findings": 1,
                "failures": 1,
                "tools": {},
            },
            "findings": [finding],
        }

    def entries(self) -> list[dict[str, object]]:
        finding = self.finding(1)
        return [
            {
                "fingerprint": module.fingerprint("doc.md", finding, "same"),
                "path": "doc.md",
                "rule": "rule",
                "severity": "error",
                "tool": "tool",
                "source": "same",
                "count": 1,
            }
        ]

    def test_changed_line_finding_is_not_suppressed(self) -> None:
        payload, suppressed, failures, resolved = module.filter_payload(self.root, self.payload(2), self.entries(), "HEAD")
        self.assertEqual(suppressed, 0)
        self.assertEqual(failures, 1)
        self.assertEqual(len(resolved), 1)
        self.assertEqual(len(payload["findings"]), 1)

    def test_unchanged_line_finding_is_suppressed(self) -> None:
        payload, suppressed, failures, resolved = module.filter_payload(self.root, self.payload(1), self.entries(), "HEAD")
        self.assertEqual(suppressed, 1)
        self.assertEqual(failures, 0)
        self.assertEqual(resolved, [])
        self.assertEqual(payload["findings"], [])


if __name__ == "__main__":
    unittest.main()
