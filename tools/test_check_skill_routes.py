from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("check_skill_routes", TOOLS / "check_skill_routes.py")
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


class SkillRoutesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.write("skills/lora-mode/SKILL.md", "# Router\n")
        self.write("skills/lora-mode/references/routing-matrix.md", "# Routes\n")
        self.write("skills/lora-mode/references/engineering-principles.md", "# Principles\n")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, path: str, text: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def test_every_skill_needs_a_route(self) -> None:
        self.write("skills/orphan/SKILL.md", "# Orphan\n")
        self.assertEqual(module.audit(self.root), ["skills/orphan"])

    def test_principle_index_counts_as_a_route(self) -> None:
        self.write("skills/principle-example/SKILL.md", "# Principle\n")
        self.write("skills/lora-mode/references/engineering-principles.md", "skill:principle-example\n")
        self.assertEqual(module.audit(self.root), [])

    def test_lora_mode_does_not_route_itself(self) -> None:
        self.assertEqual(module.audit(self.root), [])


if __name__ == "__main__":
    unittest.main()
