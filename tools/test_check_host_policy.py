from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools import check_host_policy as module


class HostPolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def skill(self, name: str, metadata: str = "") -> Path:
        directory = self.root / "skills" / name
        directory.mkdir(parents=True)
        path = directory / "SKILL.md"
        path.write_text(f"---\nname: {name}\ndescription: Test.\n{metadata}---\n# Test\n", encoding="utf-8")
        return directory

    def codex(self, directory: Path, value: str = "false") -> None:
        target = directory / "agents" / "openai.yaml"
        target.parent.mkdir()
        target.write_text(f"policy:\n  allow_implicit_invocation: {value}\n", encoding="utf-8")

    def test_implicit_skill_needs_no_codex_file(self) -> None:
        for name in (
            "debug", "oil-ui", "oil-frontend", "oil-ux", "oil-motion-effect",
            "functional-verification", "engineering-writing", "doc-guard",
        ):
            with self.subTest(name=name):
                self.skill(name)
        self.assertEqual(module.audit(self.root), [])
        self.skill("auto")
        self.assertEqual(len(module.audit(self.root)), 1)

    def test_explicit_skill_needs_matching_codex_policy(self) -> None:
        directory = self.skill("explicit", "disable-model-invocation: true\n")
        self.assertTrue(module.audit(self.root))
        self.codex(directory)
        self.assertEqual(module.audit(self.root), [])
        exception = self.skill("oil-ui", "disable-model-invocation: true\n")
        self.assertTrue(module.audit(self.root))
        self.codex(exception)
        self.assertTrue(module.audit(self.root))

    def test_conflicting_host_policies_fail(self) -> None:
        directory = self.skill("debug")
        self.codex(directory)
        self.assertEqual(len(module.audit(self.root)), 1)

    def test_invalid_boolean_fails(self) -> None:
        self.skill("bad", "disable-model-invocation: yes\n")
        self.assertEqual(len(module.audit(self.root)), 1)


if __name__ == "__main__":
    unittest.main()
