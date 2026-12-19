from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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


if __name__ == "__main__":
    unittest.main()
