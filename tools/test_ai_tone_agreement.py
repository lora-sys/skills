from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("ai_tone_agreement", TOOLS / "ai_tone_agreement.py")
assert SPEC and SPEC.loader
agreement = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(agreement)


class AiToneAgreementTests(unittest.TestCase):
    def test_stratified_sample_is_deterministic_and_blind(self) -> None:
        corpus = {"cases": [
            {"id": "a", "profile": "chat", "language": "en", "kind": "clean", "text": "Clean.", "expected": ["secret"]},
            {"id": "b", "profile": "chat", "language": "en", "kind": "seeded", "text": "Bad.", "expected": ["secret"]},
            {"id": "c", "profile": "rules", "language": "zh", "kind": "clean", "text": "干净。", "expected": []},
        ]}
        first, first_mapping = agreement.stratified_sample(corpus, 3, 7)
        second, second_mapping = agreement.stratified_sample(corpus, 3, 7)
        self.assertEqual([case["id"] for case in first], [case["id"] for case in second])
        self.assertEqual(first_mapping, second_mapping)
        self.assertEqual(set(first_mapping.values()), {"a", "b", "c"})
        self.assertTrue(all(case["id"].startswith("sample-") for case in first))
        self.assertTrue(all("expected" not in case for case in first))

    def test_kappa_and_confusion_are_reported(self) -> None:
        left = {"a": {"id": "a", "label": "defect"}, "b": {"id": "b", "label": "clean"}, "c": {"id": "c", "label": "uncertain"}}
        right = {"a": {"id": "a", "label": "defect"}, "b": {"id": "b", "label": "defect"}, "c": {"id": "c", "label": "uncertain"}}
        report = agreement.agreement(left, right)
        self.assertEqual(report["paired_cases"], 3)
        self.assertEqual(report["confusion"]["clean->defect"], 1)
        self.assertIn("three_class_kappa", report)
        self.assertIn("binary_kappa", report)

    def test_incomplete_reviewer_sets_are_rejected(self) -> None:
        left = {"x": {"id": "x", "label": "clean"}, "y": {"id": "y", "label": "defect"}}
        right = {"x": {"id": "x", "label": "clean"}}
        with self.assertRaisesRegex(ValueError, "missing=.*y"):
            agreement.agreement(left, right)

    def test_duplicate_label_ids_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "labels.jsonl"
            path.write_text('{"id":"a","label":"clean"}\n{"id":"a","label":"defect"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                agreement.load_labels(path)


if __name__ == "__main__":
    unittest.main()
