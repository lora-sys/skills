#!/usr/bin/env python3
"""Validate the routing probe fixture against the skills it names."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "trace-evals" / "routing-cases.json"
REQUIRED = {
    "id",
    "title",
    "task",
    "harness",
    "arms",
    "expected_skills",
    "expected_playbooks",
    "expected_events",
    "allowed_alternatives",
    "forbidden",
    "judge",
}


class RoutingCasesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.payload = json.loads(CASES.read_text(encoding="utf-8"))
        self.cases = self.payload["cases"]

    def test_cases_have_required_fields_and_unique_ids(self) -> None:
        ids = [case["id"] for case in self.cases]
        self.assertEqual(len(ids), len(set(ids)))
        for case in self.cases:
            self.assertEqual(REQUIRED - set(case), set(), case["id"])
            self.assertTrue(case["arms"])
            self.assertLessEqual(set(case["arms"]), {"discovery", "execution"})

    def test_named_skills_and_playbooks_exist(self) -> None:
        for case in self.cases:
            for skill in case["expected_skills"]:
                self.assertTrue((ROOT / "skills" / skill / "SKILL.md").is_file(), skill)
            for playbook in case["expected_playbooks"]:
                path = ROOT / "skills" / "lora-mode" / "playbooks" / f"{playbook}.md"
                self.assertTrue(path.is_file(), playbook)


if __name__ == "__main__":
    unittest.main()
