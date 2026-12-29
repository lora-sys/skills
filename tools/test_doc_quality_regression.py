from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGRESSION = ROOT / "trace-evals/doc-quality/regression"
CHECK = ROOT / "skills/doc-guard/scripts/check.py"


class DocumentQualityRegressionTests(unittest.TestCase):
    def test_source_and_draft_pairs(self) -> None:
        controls = json.loads((REGRESSION / "manifest.json").read_text(encoding="utf-8"))["controls"]
        # Run outside the repository so unrelated manifest errors cannot mask a bad draft.
        project = self.enterContext(tempfile.TemporaryDirectory())
        for control in controls:
            name = control["id"]
            directory = REGRESSION / name
            command = [sys.executable, str(CHECK), "--source", str(directory / "source.md"), "--format", "json"]
            if name != "explanation":
                command.extend(["--article-type", name])
            for draft in ("clean", "defect"):
                with self.subTest(name=name, draft=draft):
                    proc = subprocess.run([*command, str(directory / (draft + ".md"))], cwd=project, text=True, capture_output=True)
                    self.assertIn(proc.returncode, (0, 1), proc.stderr)
                    findings = json.loads(proc.stdout)["findings"]
                    rules = {item["rule"] for item in findings}
                    if draft == "clean":
                        self.assertEqual(proc.returncode, 0, findings)
                        self.assertTrue(rules.isdisjoint(control["expected"]), findings)
                    else:
                        self.assertTrue(set(control["expected"]) <= rules, findings)
                        self.assertEqual(proc.returncode, 0 if name == "report" else 1, findings)
