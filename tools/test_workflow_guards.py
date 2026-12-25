from __future__ import annotations

import json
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

    def test_governance_checks_root_doc_references(self) -> None:
        workflow = (WORKFLOWS / "skill-governance.yml").read_text(encoding="utf-8")
        self.assertIn("python3 tools/check_doc_references.py", workflow)

    def test_local_ci_mirror_matches_workflow_tool_versions(self) -> None:
        # test-quality: allow config - verifies CI workflow pins required tool versions and actions
        versions = json.loads((ROOT / "tools/ci-tool-versions.json").read_text(encoding="utf-8"))
        script = (ROOT / "tools/run_doc_guard_ci.sh").read_text(encoding="utf-8")
        workflow = (WORKFLOWS / "doc-guard.yml").read_text(encoding="utf-8")
        governance = (WORKFLOWS / "skill-governance.yml").read_text(encoding="utf-8")
        self.assertIn("tools/ci-tool-versions.json", script)
        self.assertIn(f'vale_${{{{ steps.tool-versions.outputs.vale }}}}_Linux_64-bit.tar.gz', workflow)
        self.assertIn(f'lychee-v${{{{ steps.tool-versions.outputs.lychee }}}}/lychee-x86_64-unknown-linux-gnu.tar.gz', workflow)
        self.assertIn(f'actionlint_${{{{ steps.tool-versions.outputs.actionlint }}}}_linux_amd64.tar.gz', governance)
        self.assertNotIn("lychee-action@", workflow)
        self.assertNotIn("rhysd/actionlint@", governance)
        self.assertEqual(set(versions), {"vale", "lychee", "actionlint"})

if __name__ == "__main__":
    unittest.main()
