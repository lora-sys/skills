from __future__ import annotations

import sys
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import fact_gate


class FactGateTests(unittest.TestCase):
    def test_changes_that_block_delivery(self) -> None:
        for source, draft, rule in (
            ("访客不得删除记录。", "访客可以删除记录。", "fact.negation-missing"),
            ("访客可以删除记录。", "访客不得删除记录。", "fact.negation-added"),
            ("管理员必须确认。", "管理员可以确认。", "fact.modality-missing"),
            ("管理员可以确认。", "管理员必须确认。", "fact.modality-strengthened"),
            ("限时 30 毫秒。", "限时 30 秒。", "fact.number-missing"),
            ("限时 30 秒。", "限时 30 分钟。", "fact.number-missing"),
            ("延迟为 30 ms。", "延迟为 30 s。", "fact.number-missing"),
            ("The study began in 2010.", "The study began.", "fact.number-missing"),
            ("Latency rose from 300 ms to 500 ms.", "Latency rose from 500 ms to 300 ms.", "fact.number-order"),
            ("Operators must verify the backup.", "Operators may verify the backup.", "fact.modality-missing"),
            ("Operators may verify the backup.", "Operators must verify the backup.", "fact.modality-strengthened"),
            ("The service stores data.", "The service does not store data.", "fact.negation-added"),
            ("Use PostgreSQL for storage.", "Use MySQL for storage.", "fact.entity-missing"),
        ):
            with self.subTest(source=source, draft=draft):
                result = fact_gate.compare(source, draft)
                self.assertFalse(result["pass"])
                self.assertIn(rule, {error["rule"] for error in result["errors"]})

    def test_typography_and_unrelated_words_do_not_change_facts(self) -> None:
        for source, draft in (
            ("限时 30 毫秒。", "限时30毫秒。"),
            ("通过率 95%。", "通过率 95 %。"),
            ("Wait 30 ms.", "Wait 30ms."),
            ("用户在等待导出。", "用户不得不等待导出。"),
            ("We ran 30 samples.", "We ran 30 trials."),
            ("The service stores data.", "The service may store data."),
        ):
            with self.subTest(source=source):
                self.assertTrue(fact_gate.compare(source, draft)["pass"])

    def test_added_number_warns_without_blocking(self) -> None:
        added = fact_gate.compare("Latency is 300 ms.", "Latency is 300 ms for 95 percent of queries.")
        self.assertTrue(added["pass"])
        self.assertIn("fact.number-added", {warning["rule"] for warning in added["warnings"]})
