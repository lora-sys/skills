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

    def test_examples_and_scenario_labels_are_not_targets(self) -> None:
        self.write("skills/how/SKILL.md", "# How\n")
        self.write("skills/lora-mode/SKILL.md", "<!--\nskill:how\n-->\n````text\n```\nskill:how\n````\n")
        matrix = "skills/lora-mode/references/routing-matrix.md"
        self.write(matrix, "| `skill:how` | 直接回答；不要加载 `skill:how` |\n\n    | 示例 | 机制 → `skill:how` |\n")
        self.assertEqual(module.audit(self.root), ["skills/how"])
        self.write(matrix, "| 解释 | 历史 → `skill:why`，机制 → `skill:how`\n")
        self.assertEqual(module.audit(self.root), [])

    def test_same_named_reference_does_not_route_a_skill(self) -> None:
        self.write("skills/blast-radius/SKILL.md", "# Impact\n")
        self.write("skills/lora-mode/references/blast-radius.md", "# Impact\n")
        matrix = "skills/lora-mode/references/routing-matrix.md"
        self.write(matrix, "| Impact | `references/blast-radius.md` |\n")
        self.assertEqual(module.audit(self.root), ["skills/blast-radius"])
        self.write(matrix, "| Impact | `skill:blast-radius` |\n")
        self.assertEqual(module.audit(self.root), [])

    def test_principle_index_counts_as_a_route(self) -> None:
        self.write("skills/principle-example/SKILL.md", "# Principle\n")
        self.write("skills/lora-mode/references/engineering-principles.md", "skill:principle-example\n")
        self.assertEqual(module.audit(self.root), [])

    def test_lora_mode_does_not_route_itself(self) -> None:
        self.assertEqual(module.audit(self.root), [])


if __name__ == "__main__":
    unittest.main()
