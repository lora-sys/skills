from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGRESSION = ROOT / "trace-evals/doc-quality/regression"
SPEC = importlib.util.spec_from_file_location("doc_guard_fact_gate", ROOT / "skills/doc-guard/scripts/fact_gate.py")
assert SPEC and SPEC.loader
fact_gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fact_gate)


class DocumentQualityRegressionTests(unittest.TestCase):
    def test_clean_controls_preserve_facts(self) -> None:
        manifest = json.loads((REGRESSION / "manifest.json").read_text(encoding="utf-8"))
        for control in manifest["controls"]:
            directory = REGRESSION / control["id"]
            result = fact_gate.compare((directory / "source.md").read_text(encoding="utf-8"), (directory / "clean.md").read_text(encoding="utf-8"))
            self.assertTrue(result["pass"], f"{control['id']}: {result['errors']}")

    def test_seeded_fact_defects_are_detected(self) -> None:
        manifest = json.loads((REGRESSION / "manifest.json").read_text(encoding="utf-8"))
        for control in manifest["controls"]:
            if not any(rule.startswith("fact.") for rule in control["expected"]):
                continue
            directory = REGRESSION / control["id"]
            result = fact_gate.compare((directory / "source.md").read_text(encoding="utf-8"), (directory / "defect.md").read_text(encoding="utf-8"))
            self.assertFalse(result["pass"], control["id"])
            rules = {error["rule"] for error in result["errors"]}
            self.assertTrue(set(control["expected"]).issubset(rules), f"{control['id']}: {rules}")

    def test_document_studio_route_exists(self) -> None:
        self.assertTrue((ROOT / "skills/lora-mode/playbooks/document-studio.md").is_file())
        self.assertTrue((ROOT / "skills/doc-studio/SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
