#!/usr/bin/env python3
"""Tests for the frozen ablation pre-registration and schedule."""

from __future__ import annotations

import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("ablation_prereg", TOOLS / "ablation_prereg.py")
prereg = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = prereg
SPEC.loader.exec_module(prereg)

REPO = TOOLS.parent


def valid_data() -> dict:
    return json.loads((REPO / "trace-evals/ablation-preregistration.json").read_text(encoding="utf-8"))


class PreregistrationTests(unittest.TestCase):
    def test_tracked_preregistration_is_valid(self) -> None:
        data = valid_data()
        self.assertEqual(prereg.validate(data), [])

    def test_rubric_must_sum_to_one_hundred(self) -> None:
        data = valid_data()
        data["tasks"][0]["rubric"][0]["points"] = 19
        self.assertTrue(any("not 100" in error for error in prereg.validate(data)))

    def test_repeats_are_frozen_at_three(self) -> None:
        data = valid_data()
        data["repeats"] = 2
        self.assertTrue(any("repeats must be 3" in error for error in prereg.validate(data)))

    def test_duplicate_task_ids_are_rejected(self) -> None:
        data = valid_data()
        data["tasks"].append(copy.deepcopy(data["tasks"][0]))
        self.assertTrue(any("duplicate task id" in error for error in prereg.validate(data)))

    def test_schedule_is_deterministic_and_covers_every_arm(self) -> None:
        data = valid_data()
        first = prereg.schedule(data)
        self.assertEqual(first, prereg.schedule(copy.deepcopy(data)))
        self.assertEqual(len(first), len(data["tasks"]) * data["repeats"])
        for entry in first:
            self.assertEqual(sorted(entry["arm_order"]), ["A", "B", "C"])

    def test_schedule_changes_with_seed(self) -> None:
        data = valid_data()
        first = prereg.schedule(data)
        data["seed"] += 1
        second = prereg.schedule(data)
        self.assertNotEqual([item["arm_order"] for item in first], [item["arm_order"] for item in second])

    def test_blocked_preregistration_cannot_start_a_paid_run(self) -> None:
        data = valid_data()
        data["status"] = "blocked"
        data["authorization"] = {"paid_runs": False, "budget_usd": 0}
        data["harness_capabilities"]["physical_arm_isolation"] = False
        reasons = prereg.gate(data)
        self.assertTrue(any("paid runs are not authorized" in reason for reason in reasons))
        self.assertTrue(any("physical_arm_isolation" in reason for reason in reasons))
        self.assertTrue(any("status" in reason for reason in reasons))

    def test_ready_preregistration_unblocks_only_when_every_capability_holds(self) -> None:
        data = valid_data()
        data["status"] = "ready"
        data["authorization"] = {"paid_runs": True, "budget_usd": 10}
        for name in prereg.CAPABILITIES:
            data["harness_capabilities"][name] = True
        self.assertEqual(prereg.gate(data), [])
        data["harness_capabilities"]["leak_audit"] = False
        self.assertEqual(prereg.gate(data), ["harness capability not ready: leak_audit"])

    def test_hash_matches_tracked_preregistration_file(self) -> None:
        path = REPO / "trace-evals/ablation-preregistration.json"
        expected = (REPO / "trace-evals/ablation-preregistration.sha256").read_text(encoding="utf-8").split()[0]
        self.assertEqual(prereg.sha256(path), expected)


if __name__ == "__main__":
    unittest.main()
