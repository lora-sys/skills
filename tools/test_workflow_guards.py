from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"
PIN_RE = re.compile(r"@(?:v?\d+\.\d+\.\d+|[0-9a-f]{40})$")


class WorkflowGuardTests(unittest.TestCase):
    def test_third_party_actions_use_exact_versions(self) -> None:
        for path in WORKFLOWS.glob("*.yml"):
            for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                match = re.search(r"uses:\s*([^\s]+)", line)
                if not match or match.group(1).startswith("./"):
                    continue
                self.assertRegex(match.group(1), PIN_RE, f"{path.name}:{line_number} uses a mutable action reference")

    def test_doc_guard_uses_locked_npm_install(self) -> None:
        workflow = (WORKFLOWS / "doc-guard.yml").read_text(encoding="utf-8")
        self.assertIn("npm ci --prefix skills/doc-studio", workflow)
        self.assertNotIn("npm install --prefix skills/doc-studio", workflow)

    def test_local_ci_mirror_exists_and_is_executable(self) -> None:
        script = ROOT / "tools/run_doc_guard_ci.sh"
        self.assertTrue(script.is_file())
        self.assertTrue(script.stat().st_mode & 0o111)


if __name__ == "__main__":
    unittest.main()
