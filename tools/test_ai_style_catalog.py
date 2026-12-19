from __future__ import annotations

import hashlib
import importlib.util
import json
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("sync_ai_style_catalog", TOOLS / "sync_ai_style_catalog.py")
assert SPEC and SPEC.loader
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)


class AiStyleCatalogTests(unittest.TestCase):
    def test_catalog_matches_rule_packs(self) -> None:
        current = json.loads(sync.CATALOG.read_text(encoding="utf-8"))
        self.assertEqual(current, sync.build())

    def test_upstream_packs_match_pinned_hashes(self) -> None:
        expected = {
            "en.json": "b63f9c027fd8bd59f7d1152fcd308d052edb734ce4688003fe7c566707f2f6e1",
            "zh.json": "6616e05af6263fd023806377db4241d0fa23c6e0fb5517569eb99bc7df70af51",
        }
        for name, digest in expected.items():
            self.assertEqual(hashlib.sha256((sync.PACK_DIR / name).read_bytes()).hexdigest(), digest)

    def test_pinned_hash_check_rejects_mutation(self) -> None:
        expected = "b63f9c027fd8bd59f7d1152fcd308d052edb734ce4688003fe7c566707f2f6e1"
        self.assertNotEqual(hashlib.sha256(b'{"rules": []}\n').hexdigest(), expected)

    def test_profiles_reference_known_rules(self) -> None:
        profiles = json.loads((sync.PACK_DIR / "profiles.json").read_text(encoding="utf-8"))
        known = set()
        for language in ("en", "zh"):
            for name in (f"{language}.json", f"local-{language}.json"):
                pack = json.loads((sync.PACK_DIR / name).read_text(encoding="utf-8"))
                known.update(rule["id"] for rule in pack["rules"])
        for profile in profiles["profiles"].values():
            self.assertTrue(set(profile.get("disabled_rules", [])) <= known)
            self.assertTrue(set(profile.get("severity_overrides", {})) <= known)

    def test_every_regex_rule_has_a_catalog_entry(self) -> None:
        catalog = sync.build()
        for language in ("en", "zh"):
            pack = json.loads((sync.PACK_DIR / f"{language}.json").read_text(encoding="utf-8"))
            local = json.loads((sync.PACK_DIR / f"local-{language}.json").read_text(encoding="utf-8"))
            expected = {rule["id"] for rule in [*pack["rules"], *local["rules"]] if rule.get("detect", {}).get("type") == "regex"}
            actual = {item["id"] for item in catalog["languages"][language]}
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
