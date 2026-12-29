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
        self.assertCountEqual((skill["name"] for skill in self.payload["skills"]),
                              (path.parent.name for path in (mapping.ROOT / "skills").glob("*/SKILL.md")))

    def test_ai_tone_has_one_owner_and_explicit_consumers(self) -> None:
        suite = next(item for item in self.payload["shared_suites"] if item["name"] == "ai-tone")
        self.assertEqual(suite["owner"], "doc-guard")
        self.assertEqual(suite["consumers"], ["unslop"])

    def test_top_down_and_bottom_up_resolve_the_same_owner(self) -> None:
        top = mapping.render_skill(self.payload, "doc-guard")
        bottom = mapping.render_test(self.payload, "skills/doc-guard/tests/test_check.py")
        self.assertIn("writing-quality", top)
        self.assertIn("ai-tone", top)
        self.assertIn("skill=doc-guard", bottom)
        self.assertIn("module=writing-quality", bottom)

    def test_shared_files_resolve_to_owner_and_consumers(self) -> None:
        resolved = mapping.render_test(self.payload, "tools/test_ai_tone_benchmark.py")
        self.assertIn("suite=ai-tone", resolved)
        self.assertIn("owner=doc-guard", resolved)
        self.assertIn("consumers=unslop", resolved)
        self.assertIn("owner=doc-guard", mapping.render_test(self.payload, "tools/test_doc_quality_regression.py"))

    def test_owner_metadata_drift_is_rejected(self) -> None:
        payload = json.loads(json.dumps(self.payload))
        next(item for item in payload["shared_suites"] if item["name"] == "ai-tone")["owner"] = "unslop"
        self.assertTrue(any("metadata drift" in error for error in mapping.validate(payload)))

    def test_unowned_test_path_is_reported(self) -> None:
        self.assertIn("unowned", mapping.render_test(self.payload, "docs/not-a-test.py"))


if __name__ == "__main__":
    unittest.main()
