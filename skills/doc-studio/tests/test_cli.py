from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
LINT = SKILL_DIR / "scripts/lint-copy.mjs"
ARTICLES = SKILL_DIR / "scripts/check-articles.mjs"


class CliTests(unittest.TestCase):
    def run_node(self, script: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["node", str(script), *args], text=True, capture_output=True, check=False)

    def test_cli_resolves_paths_from_repository_root(self) -> None:
        lint = subprocess.run(["node", str(LINT), "README.md"], cwd=SKILL_DIR, text=True, capture_output=True, check=False)
        self.assertEqual(lint.returncode, 0, lint.stdout + lint.stderr)
        article = subprocess.run(
            ["node", str(ARTICLES), "trace-evals/doc-quality/regression/prd/clean.md", "--source", "trace-evals/doc-quality/regression/prd/source.md", "--type", "prd"],
            cwd=SKILL_DIR,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(article.returncode, 0, article.stdout + article.stderr)

    def test_lint_copy_reports_rule_reason_and_suggestion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.md"
            path.write_text("# Draft\n\nGreat question. It is important to note that we must delve into this topic.\n", encoding="utf-8")
            result = self.run_node(LINT, str(path))
            self.assertEqual(result.returncode, 1)
            self.assertIn("draft.md:3", result.stdout)
            self.assertIn("原因:", result.stdout)
            self.assertIn("建议:", result.stdout)

    def test_lint_copy_skips_json_only_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.json"
            path.write_text("{}\n", encoding="utf-8")
            result = self.run_node(LINT, str(path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("no Markdown files", result.stdout)

    def test_lint_copy_accepts_clean_prose(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.md"
            path.write_text("# Result\n\nThe script validates JSON files and reports missing fields.\n", encoding="utf-8")
            result = self.run_node(LINT, str(path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_check_articles_detects_fact_loss(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.md"
            article = Path(tmp) / "article.md"
            source.write_text("# Source\n\nThe study began in 2010.\n", encoding="utf-8")
            article.write_text("# Report\n\n## Result\n\nThe study began.\n\n## Method\n\nReview.\n\n## Evidence\n\nRecords.\n\n## Limitations\nNone stated.\n", encoding="utf-8")
            result = self.run_node(ARTICLES, str(article), "--source", str(source), "--type", "report")
            self.assertEqual(result.returncode, 1)
            self.assertIn("fact.number-missing", result.stdout)

    def test_check_articles_requires_source_and_valid_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            article = Path(tmp) / "article.md"
            article.write_text("# Article\n\nText.\n", encoding="utf-8")
            missing_source = self.run_node(ARTICLES, str(article), "--type", "report")
            self.assertEqual(missing_source.returncode, 1)
            self.assertIn("source.missing", missing_source.stdout)
            invalid_type = self.run_node(ARTICLES, str(article), "--type", "unknown", "--allow-no-source")
            self.assertEqual(invalid_type.returncode, 1)
            self.assertIn("type.invalid", invalid_type.stdout)

    def test_check_articles_emits_json_and_can_skip_duplicate_fact_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.md"
            article = Path(tmp) / "article.md"
            source.write_text("# Source\n\nThe study began in 2010.\n", encoding="utf-8")
            article.write_text("# Report\n\n## Result\n\nThe study began.\n\n## Method\n\nReview.\n\n## Evidence\n\nRecords.\n\n## Limitations\nNone stated.\n", encoding="utf-8")
            result = self.run_node(ARTICLES, str(article), "--source", str(source), "--type", "report", "--skip-fact-gate", "--format", "json")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["summary"]["findings"], 0)

    def test_check_articles_detects_missing_alt_and_heading(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            article = Path(tmp) / "article.md"
            article.write_text("# Report\n\n![](image.png)\n", encoding="utf-8")
            result = self.run_node(ARTICLES, str(article), "--type", "report", "--allow-no-source")
            self.assertEqual(result.returncode, 1)
            self.assertIn("image.alt", result.stdout)
            self.assertIn("heading.required", result.stdout)

    def test_check_articles_detects_missing_image(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            article = Path(tmp) / "article.md"
            article.write_text("# Report\n\n![Diagram](missing.png)\n", encoding="utf-8")
            result = self.run_node(ARTICLES, str(article), "--type", "report")
            self.assertEqual(result.returncode, 1)
            self.assertIn("image.missing", result.stdout)


if __name__ == "__main__":
    unittest.main()
