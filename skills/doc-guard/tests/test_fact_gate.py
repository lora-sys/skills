from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("doc_guard_fact_gate", SKILL_DIR / "scripts" / "fact_gate.py")
assert SPEC and SPEC.loader
fact_gate = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = fact_gate
SPEC.loader.exec_module(fact_gate)


class FactGateTests(unittest.TestCase):
    def test_missing_number_is_rejected(self) -> None:
        result = fact_gate.compare("The study began in 2010.", "The study began.")
        self.assertFalse(result["pass"])
        self.assertEqual(result["errors"][0]["rule"], "fact.number-missing")

    def test_changed_modality_is_rejected(self) -> None:
        result = fact_gate.compare("Operators must verify the backup.", "Operators may verify the backup.")
        self.assertFalse(result["pass"])
        self.assertEqual(result["errors"][0]["rule"], "fact.modality-missing")

    def test_added_non_mandatory_modal_is_allowed(self) -> None:
        result = fact_gate.compare("The service stores data.", "The service may store data.")
        self.assertTrue(result["pass"])

    def test_added_number_and_order_change_are_detected(self) -> None:
        added = fact_gate.compare("Latency is 300 ms.", "Latency is 300 ms for 95 percent of queries.")
        self.assertTrue(added["pass"])
        self.assertIn("fact.number-added", {warning["rule"] for warning in added["warnings"]})
        reversed_order = fact_gate.compare("Latency fell from 300 ms to 500 ms.", "Latency fell from 500 ms to 300 ms.")
        self.assertFalse(reversed_order["pass"])
        self.assertIn("fact.number-order", {error["rule"] for error in reversed_order["errors"]})

    def test_strengthened_modality_and_added_negation_are_rejected(self) -> None:
        strengthened = fact_gate.compare("Operators may verify the backup.", "Operators must verify the backup.")
        self.assertFalse(strengthened["pass"])
        self.assertIn("fact.modality-strengthened", {error["rule"] for error in strengthened["errors"]})
        negation = fact_gate.compare("The service stores data.", "The service does not store data.")
        self.assertFalse(negation["pass"])
        self.assertIn("fact.negation-added", {error["rule"] for error in negation["errors"]})

    def test_entity_substitution_is_rejected(self) -> None:
        result = fact_gate.compare("Use PostgreSQL for the primary datastore.", "Use MySQL for the primary datastore.")
        self.assertFalse(result["pass"])
        self.assertIn("fact.entity-missing", {error["rule"] for error in result["errors"]})

    def test_check_cli_reports_source_fact_loss(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.md"
            candidate = Path(tmp) / "candidate.md"
            source.write_text("# Source\n\nThe study began in 2010.\n", encoding="utf-8")
            candidate.write_text("# Candidate\n\nThe study began.\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SKILL_DIR / "scripts" / "check.py"), str(candidate), "--source", str(source), "--format", "json"],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("fact.number-missing", result.stdout)


if __name__ == "__main__":
    unittest.main()
