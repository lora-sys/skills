from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("generate_ai_tone_corpora", ROOT / "tools" / "generate_ai_tone_corpora.py")
assert SPEC and SPEC.loader
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


class AiToneCorpusTests(unittest.TestCase):
    def test_frozen_corpora_are_reproducible(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "generate_ai_tone_corpora.py"), "--check", "--output-dir", str(ROOT / "trace-evals" / "ai-tone" / "synthetic")],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("PASS reproducible outputs", completed.stdout)

    def test_development_and_holdout_clean_text_do_not_overlap(self) -> None:
        directory = ROOT / "trace-evals" / "ai-tone" / "synthetic"
        dev = json.loads((directory / "dev.json").read_text(encoding="utf-8"))["cases"]
        holdout = json.loads((directory / "holdout.json").read_text(encoding="utf-8"))["cases"]
        dev_clean = {case["text"] for case in dev if case["kind"] == "clean"}
        holdout_clean = {case["text"] for case in holdout if case["kind"] == "clean"}
        self.assertFalse(dev_clean & holdout_clean)
        self.assertTrue(all(len(pairs) == 8 for pairs in generator.FACTS.values()))

    def test_each_profile_has_preservation_cases(self) -> None:
        directory = ROOT / "trace-evals" / "ai-tone" / "synthetic"
        for name in ("dev", "holdout"):
            cases = json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))["cases"]
            profiles = {case["profile"] for case in cases if case["kind"] == "preservation"}
            if name == "dev":
                self.assertEqual(profiles, set(generator.PROFILES))
            else:
                self.assertGreaterEqual(len(profiles), 7)


if __name__ == "__main__":
    unittest.main()
