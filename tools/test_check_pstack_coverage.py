from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("check_pstack_coverage", TOOLS / "check_pstack_coverage.py")
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


class CoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manifest = self.root / "coverage.json"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_manifest(self, rows: list[dict]) -> None:
        self.manifest.write_text(json.dumps({"skills": rows}), encoding="utf-8")

    def test_missing_resource_fails(self) -> None:
        target = self.root / "skills" / "tdd"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("---\nname: tdd\n---\n", encoding="utf-8")
        (target / "LICENSE").write_text("MIT", encoding="utf-8")
        self.write_manifest([{"source": "tdd", "target": "tdd", "status": "imported", "files": [{"path": "references/missing.md", "local_sha256": "x"}]}])
        self.assertTrue(any("missing resource" in e for e in module.audit(self.root, self.manifest, require_full=False)))

    def test_changed_hash_requires_regeneration(self) -> None:
        target = self.root / "skills" / "tdd"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("changed", encoding="utf-8")
        (target / "LICENSE").write_text("MIT", encoding="utf-8")
        self.write_manifest([{"source": "tdd", "target": "tdd", "status": "imported", "files": [{"path": "SKILL.md", "local_sha256": "old"}]}])
        self.assertTrue(any("hash changed" in e for e in module.audit(self.root, self.manifest, require_full=False)))

    def test_excluded_poteto_mode_has_no_local_directory(self) -> None:
        self.write_manifest([{"source": "poteto-mode", "target": "poteto-mode", "status": "excluded", "files": [{"path": "SKILL.md", "missing": True}]}])
        self.assertEqual(module.audit(self.root, self.manifest, require_full=False), [])

    def test_removed_skill_has_no_local_directory(self) -> None:
        self.write_manifest([{"source": "ketchup", "target": "ketchup", "status": "removed", "files": []}])
        self.assertEqual(module.audit(self.root, self.manifest, require_full=False), [])
        (self.root / "skills" / "ketchup").mkdir(parents=True)
        self.assertTrue(any("still present" in error for error in module.audit(self.root, self.manifest, require_full=False)))


if __name__ == "__main__":
    unittest.main()
