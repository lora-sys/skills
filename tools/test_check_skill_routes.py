from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools import check_skill_routes as module


class SkillRoutesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.write("skills/lora-mode/SKILL.md", "# Router\n")
        self.write("skills/lora-mode/references/routing-matrix.md", "# Routes\n")
        self.write("skills/lora-mode/references/engineering-principles.md", "# Principles\n")

    def write(self, path: str, text: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def test_every_skill_needs_a_route(self) -> None:
        self.write("skills/orphan/SKILL.md", "# Orphan\n")
        self.assertEqual(module.audit(self.root), ["skills/orphan"])

    def test_substrings_and_prose_are_not_routes(self) -> None:
        self.write("skills/how/SKILL.md", "# How\n")
        self.write("skills/lora-mode/SKILL.md", "how to use `skill:show-me-your-work` and `skill:how-to`\n")
        self.assertEqual(module.audit(self.root), ["skills/how"])

    def test_reference_route_must_exist(self) -> None:
        self.write("skills/example/SKILL.md", "# Example\n")
        self.write("skills/lora-mode/references/routing-matrix.md", "| Example | `references/example.md` |\n")
        self.assertEqual(module.audit(self.root), ["skills/example"])
        self.write("skills/lora-mode/references/example.md", "# Example\n")
        self.assertEqual(module.audit(self.root), [])

    def test_principle_index_counts_as_a_route(self) -> None:
        self.write("skills/principle-example/SKILL.md", "# Principle\n")
        self.write("skills/lora-mode/references/engineering-principles.md", "skill:principle-example\n")
        self.assertEqual(module.audit(self.root), [])

    def test_lora_mode_does_not_route_itself(self) -> None:
        self.assertEqual(module.audit(self.root), [])


if __name__ == "__main__":
    unittest.main()
