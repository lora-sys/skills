from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("sync_oil_companions", TOOLS / "sync_oil_companions.py")
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class SyncOilCompanionsTests(unittest.TestCase):
    def test_sync_applies_overlay_and_becomes_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in module.COMPANIONS:
                source = root / "skills/oil-ui/skills" / name
                source.mkdir(parents=True)
                (source / "SKILL.md").write_text(f"---\nname: {name}\n---\n\n# {name}\n\nUpstream text.\n", encoding="utf-8")
                overlay = root / "tools/oil-overlays" / name
                (overlay / "references").mkdir(parents=True)
                (overlay / "skill-intro.md").write_text("> Lora overlay\n", encoding="utf-8")
                (overlay / "references/lora-integration.md").write_text("# Integration\n", encoding="utf-8")
            self.assertEqual(module.sync(root, False), 1)
            self.assertEqual(module.sync(root, True), 0)
            self.assertEqual(module.sync(root, False), 0)
            skill = (root / "skills/oil-ux/SKILL.md").read_text(encoding="utf-8")
            self.assertIn("> Lora overlay", skill)
            self.assertTrue((root / "skills/oil-ux/references/lora-integration.md").is_file())


if __name__ == "__main__":
    unittest.main()
