from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("skill_test_map", TOOLS / "skill_test_map.py")
assert SPEC and SPEC.loader
mapping = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mapping)


class SkillTestMapTests(unittest.TestCase):
    def setUp(self) -> None:
        self.payload = json.loads(mapping.MAP_PATH.read_text(encoding="utf-8"))

    def test_map_covers_every_skill_and_declared_paths_exist(self) -> None:
        self.assertEqual(mapping.validate(self.payload), [])
        self.assertEqual(len(self.payload["skills"]), 88)

    def test_ai_tone_has_one_owner_and_explicit_consumers(self) -> None:
        suite = next(item for item in self.payload["shared_suites"] if item["name"] == "ai-tone")
        self.assertEqual(suite["owner"], "doc-guard")
        self.assertEqual(suite["consumers"], ["unslop", "doc-studio"])
        self.assertEqual(suite["owner"], "doc-guard")

    def test_top_down_and_bottom_up_resolve_the_same_owner(self) -> None:
        top = mapping.render_skill(self.payload, "doc-guard")
        bottom = mapping.render_test(self.payload, "skills/doc-guard/tests/test_check.py")
        self.assertIn("writing-quality", top)
        self.assertIn("ai-tone", top)
        self.assertIn("skill=doc-guard", bottom)
        self.assertIn("module=writing-quality", bottom)

    def test_unowned_test_path_is_reported(self) -> None:
        self.assertIn("unowned", mapping.render_test(self.payload, "tools/not-a-skill-test.py"))


if __name__ == "__main__":
    unittest.main()
