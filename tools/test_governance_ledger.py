#!/usr/bin/env python3
"""Tests for the local governance ledger."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("governance_ledger", TOOLS / "governance_ledger.py")
ledger = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = ledger
SPEC.loader.exec_module(ledger)


class GovernanceLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.db = self.root / "ledger.sqlite"
        self.connection = ledger.connect(self.db)

    def tearDown(self) -> None:
        self.connection.close()
        self.temp.cleanup()

    def test_event_id_is_idempotent(self) -> None:
        first = ledger.record(self.connection, "e1", "sig", "session:abc")
        second = ledger.record(self.connection, "e1", "sig", "session:abc")
        self.assertEqual(first["discovered_at"], second["discovered_at"])
        self.assertEqual(second["signature_count"], 1)

    def test_two_events_need_reflection(self) -> None:
        ledger.record(self.connection, "e1", "sig", "session:abc")
        result = ledger.record(self.connection, "e2", "sig", "session:def")
        self.assertEqual(result["signature_count"], 2)
        self.assertTrue(result["needs_reflection"])
        self.assertEqual([item["signature"] for item in ledger.pending(self.connection)], ["sig"])

    def test_high_cost_needs_reflection_after_one_event(self) -> None:
        result = ledger.record(self.connection, "e1", "sig", "pr:42", cost="high")
        self.assertTrue(result["needs_reflection"])

    def test_status_moves_one_step(self) -> None:
        ledger.record(self.connection, "e1", "sig", "session:abc")
        moved = ledger.advance(self.connection, "e1", "confirmed")
        self.assertEqual(moved["status"], "confirmed")
        with self.assertRaises(ValueError):
            ledger.advance(self.connection, "e1", "verified")

    def test_pending_excludes_verified(self) -> None:
        ledger.record(self.connection, "e1", "sig", "session:abc")
        ledger.record(self.connection, "e2", "sig", "session:def")
        ledger.advance(self.connection, "e1", "confirmed")
        ledger.advance(self.connection, "e1", "enforced")
        ledger.advance(self.connection, "e1", "verified")
        self.assertEqual(ledger.pending(self.connection), [])

    def test_evidence_rejects_multiline_prompt(self) -> None:
        with self.assertRaises(ValueError):
            ledger.record(self.connection, "e1", "sig", "line one\nline two")

    def test_default_db_uses_git_common_dir(self) -> None:
        path = ledger.default_db(self.root)
        self.assertEqual(path.parent.name, "agent-governance")
        self.assertEqual(path.name, "ledger.sqlite")


if __name__ == "__main__":
    unittest.main()
