#!/usr/bin/env python3
"""Tests for the agent-facing text inventory."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("agent_text_inventory", TOOLS / "agent_text_inventory.py")
inventory = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = inventory
SPEC.loader.exec_module(inventory)


class InventoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.write("AGENTS.md", "Never push to main. Run python3 tools/skill_audit.py.\n")
        self.write("skills/x/SKILL.md", "---\nname: x\ndescription: X.\n---\nMust run the test.\n")
        self.write("skills/x/playbooks/run.md", "1. **Run.** Use git status.\n")
        self.write("skills/oil-ui/SKILL.md", "---\nname: oil-ui\ndescription: Upstream.\n---\nText.\n")
        self.write("trace-evals/fixtures/f.md", "fixture text\n")
        self.write("notes.md", "Unclassified text.\n")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        self.policy = {
            "schema_version": 1,
            "defaults": {"owner": "test"},
            "budgets": {"AGENTS.md": 5},
            "rules": [
                {"glob": "AGENTS.md", "scope": "resident", "classification": "enforceable"},
                {"glob": "skills/oil-ui/**", "scope": "upstream", "classification": "upstream"},
                {"glob": "trace-evals/fixtures/**", "scope": "fixture", "classification": "fixture"},
                {"glob": "skills/*/SKILL.md", "scope": "resident", "classification": "trigger-surface"},
                {"glob": "skills/*/playbooks/**", "scope": "lazy", "classification": "procedure"},
            ],
        }

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_flags_unclassified_and_over_budget(self) -> None:
        payload = inventory.inspect(self.root, self.policy)
        self.assertEqual(payload["unclassified"], ["notes.md"])
        self.assertEqual(
            payload["budget_violations"],
            [{"path": "AGENTS.md", "bytes": len("Never push to main. Run python3 tools/skill_audit.py.\n"), "max_bytes": 5}],
        )

    def test_marks_scope_and_fixture_without_parsing_claims(self) -> None:
        payload = inventory.inspect(self.root, self.policy)
        entries = {item["path"]: item for item in payload["files"]}
        self.assertEqual(entries["skills/x/playbooks/run.md"]["scope"], "lazy")
        self.assertEqual(entries["skills/oil-ui/SKILL.md"]["scope"], "upstream")
        self.assertEqual(entries["trace-evals/fixtures/f.md"]["claims"], {"fixture": 1})

    def test_renders_unclassified_and_budget_sections(self) -> None:
        text = inventory.render_markdown(inventory.inspect(self.root, self.policy))
        self.assertIn("## Unclassified", text)
        self.assertIn("## Budget violations", text)
        self.assertIn("`notes.md`", text)


if __name__ == "__main__":
    unittest.main()
