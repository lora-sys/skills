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


if __name__ == "__main__":
    unittest.main()
