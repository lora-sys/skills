#!/usr/bin/env python3
"""Tests for the bounded documentation-governance Stop hook."""

from __future__ import annotations

import hashlib
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location("agent_harness_hook", TOOLS / "agent_harness_hook.py")
hook = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = hook
SPEC.loader.exec_module(hook)

import governance_ledger as ledger  # noqa: E402


class HookTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = self.root / "ledger.sqlite"
        self.prompt = "Audit agent-facing text and enforce it."
        self.old_sha = hook.PROMPT_SHA
        hook.PROMPT_SHA = hashlib.sha256(self.prompt.encode()).hexdigest()
        path = self.root / "skills/lora-mode/playbooks/code-cleanup.md"
        path.parent.mkdir(parents=True)
        path.write_text(f"# Cleanup\n\n```text\n{self.prompt}\n```\n", encoding="utf-8")
        self.path = path

    def tearDown(self) -> None:
        hook.PROMPT_SHA = self.old_sha
        self.temp.cleanup()

    def payload(self, **extra: object) -> dict[str, object]:
        return {"cwd": str(self.root), "session_id": "s1", "ledger": str(self.db), **extra}

    def seed(self, count: int = 2) -> None:
        connection = ledger.connect(self.db)
        for index in range(count):
            ledger.record(connection, f"e{index}", "same-signature", f"session:{index}")
        connection.close()

    def test_no_ledger_is_silent(self) -> None:
        self.assertIsNone(hook.decide(self.payload()))

    def test_single_low_cost_event_is_silent(self) -> None:
        self.seed(1)
        self.assertIsNone(hook.decide(self.payload()))

    def test_repeated_signature_blocks_and_injects_prompt(self) -> None:
        self.seed()
        result = hook.decide(self.payload())
        self.assertIsNotNone(result)
        self.assertEqual(result["decision"], "block")
        self.assertIn(self.prompt, result["reason"])
        self.assertIn(str(self.path), result["reason"])

    def test_blocks_at_most_twice_per_session(self) -> None:
        self.seed()
        self.assertIsNotNone(hook.decide(self.payload()))
        self.assertIsNotNone(hook.decide(self.payload()))
        self.assertIsNone(hook.decide(self.payload()))

    def test_stop_hook_active_never_blocks(self) -> None:
        self.seed()
        self.assertIsNone(hook.decide(self.payload(stop_hook_active=True)))

    def test_hash_mismatch_does_not_inject(self) -> None:
        self.seed()
        hook.PROMPT_SHA = "0" * 64
        self.assertIsNone(hook.decide(self.payload()))


if __name__ == "__main__":
    unittest.main()
