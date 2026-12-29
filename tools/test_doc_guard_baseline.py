import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import doc_guard_baseline as guard


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.doc = self.root / "doc.md"
        self.doc.write_text("same\noriginal\n\nlast\n")
        for args in (["init", "-q"], ["add", "doc.md"],
                     ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "base"]):
            subprocess.run(["git", *args], cwd=self.root, check=True)

    def test_only_unchanged_occurrences_can_use_the_baseline(self):
        self.doc.write_text("same\nsame\n\nlast\n")
        baseline = {"doc.md": [["vale", "rule", "same", 1], ["vale", "rule", "<blank between 'original' and 'last'>", 1]]}
        old = {"path": str(self.doc), "tool": "vale", "rule": "rule", "line": 1, "severity": "error"}
        added = dict(old, line=2)
        failed = dict(old, line=None, rule="tool.failed")
        blank = dict(old, line=3)
        findings = [added, old, old, failed, blank]
        self.assertEqual(guard.remaining_findings(self.root, "HEAD", findings, baseline), [added, old, failed, blank])

    def test_renamed_document_is_new_and_both_paths_are_checked(self):
        new = self.doc.rename(self.root / "new name.md")
        self.assertEqual(guard.changed_documents(self.root, "HEAD"), [self.doc, new])
        self.assertEqual(guard.unchanged_sources(self.root, "HEAD", new.name), {})
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)
        self.assertEqual(guard.changed_documents(self.root, "HEAD"), [self.doc, new])
        self.assertEqual(guard.unchanged_sources(self.root, "HEAD", new.name), {})
