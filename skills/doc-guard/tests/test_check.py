from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check.py"


class DocGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def cli(self, *args: str, status: int = 0, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        proc = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.root, capture_output=True, text=True)
        self.assertEqual(proc.returncode, status, proc.stderr or proc.stdout)
        return proc

    def findings(self, *args: str, status: int = 0, cwd: Path | None = None) -> list[dict]:
        return json.loads(self.cli(*args, "--format", "json", status=status, cwd=cwd).stdout)["findings"]

    def test_prd_checks_real_headings_and_source_facts(self) -> None:
        (self.root / "notes.md").write_text("访客不得删除记录。限时 30 毫秒。\n")
        args = ("draft.md", "--source", "notes.md", "--article-type", "prd", "--no-prose")
        draft = self.root / "draft.md"
        for headings in ("问题|目标|非目标|验收标准", "Problem|Goals|Non-goals|Acceptance criteria"):
            with self.subTest(headings=headings):
                problem, goals, excluded, acceptance = headings.split("|")
                text = (f"# 产品\n\n## {problem}\n\n访客可以删除记录。限时 30 秒。\n\n"
                        f"## {excluded}\n\n```md\n## {goals}\n![](example.png)\n```\n\n## {acceptance}\n")
                draft.write_text(text)
                errors = [f for f in self.findings(*args, status=1) if f["severity"] == "error"]
                self.assertCountEqual([f["rule"] for f in errors], ["heading.required", "fact.negation-missing", "fact.number-missing"])
                self.assertTrue(all(f["suggestion"] for f in errors))
                draft.write_text(text.replace("可以", "不得").replace("30 秒", "30 毫秒") + f"\n## {goals}\n")
                self.cli(*args)

    def test_source_comparison_flags_order_and_leaves_ownership_to_review(self) -> None:
        (self.root / "notes.md").write_text("导入限时 30 秒，导出限时 60 秒。\n")
        draft = self.root / "draft.md"
        args = ("draft.md", "--source", "notes.md", "--no-prose")
        draft.write_text("导出限时 30 秒，导入限时 60 秒。\n")
        report = json.loads(self.cli(*args, "--format", "json").stdout)
        self.assertIn("manual_review", report["summary"])
        draft.write_text("导出限时 60 秒，导入限时 30 秒。\n")
        self.assertEqual([f["rule"] for f in self.findings(*args, status=1)], ["fact.number-order"])

    def test_report_warns_when_the_result_is_buried(self) -> None:
        (self.root / "notes.md").write_text("Latency fell from 480 ms to 210 ms.\n")
        result = "## Result\n\nLatency fell from 480 ms to 210 ms.\n\n"
        detail = "## Method\n\nRun the benchmark.\n\n## Evidence\n\nSee logs.\n\n## Limitations\n\nSmall sample.\n\n"
        for body, expected in ((result + detail, []), (detail + result, ["heading.result-first"])):
            (self.root / "report.md").write_text("# Latency\n\n" + body)
            issues = self.findings("report.md", "--source", "notes.md", "--article-type", "report")
            self.assertEqual([f["rule"] for f in issues], expected)

    def test_article_resolves_source_and_image_from_project(self) -> None:
        (self.root / ".git").mkdir()
        docs = self.root / "docs"
        docs.mkdir()
        article = docs / "report.md"
        article.write_text("# Report\n\n## Result\n\n![](missing.png)\n\n## Method\n\n## Evidence\n")
        args = (article.name, "--article-type", "report")
        self.assertIn("source.missing", self.cli(*args, cwd=docs, status=1).stdout)
        self.assertIn("source.same-file", self.cli(*args, "--source", article.name, cwd=docs, status=1).stdout)
        source = self.root / "sources/docs/report.md"
        source.parent.mkdir(parents=True)
        source.write_text("Latency was 3 ms.\n")
        issues = self.findings(*args, cwd=docs, status=1)
        self.assertCountEqual([f["rule"] for f in issues], ["image.alt", "image.missing", "heading.required", "fact.number-missing"])
        for issue in issues:
            self.assertEqual(Path(issue["path"]), article)
            if issue["rule"].startswith("image."):
                self.assertEqual((issue["line"], issue["source_line"]), (5, "![](missing.png)"))

    def test_invalid_cli_arguments(self) -> None:
        (self.root / "a.json").write_text("{}\n")
        for args in (("a.json", "--article-type", "report"), (".", "--source", "a.json"),
                     ("a.json", "--article-type", "missing"), ("--text", "test", "--profile", "unknown")):
            with self.subTest(args=args):
                self.assertIn("error:", self.cli(*args, status=2).stderr)

    def test_graph_reports_duplicate_unknown_and_cycle(self) -> None:
        (self.root / "a.md").write_text("---\nid: A\n---\n# A\n\nSee [[B]].\n")
        (self.root / "b.md").write_text("---\nid: B\n---\n# B\n\nSee [[A]] and [[MISSING]].\n")
        (self.root / "duplicate.md").write_text("---\nid: A\n---\n# Duplicate\n")
        issues = self.findings("a.md", "b.md", "--no-prose", status=1)
        self.assertEqual({f["rule"] for f in issues}, {"graph.duplicate-id", "graph.unknown-reference", "graph.cycle"})

    def test_graph_resolves_list_dependencies_and_csv_ids(self) -> None:
        (self.root / "ids.csv").write_text("id,name\nA,Alpha\nB,Beta\n")
        (self.root / "unrelated.md").write_text("---\nid: A\n---\n# Duplicate\n")
        (self.root / "ref.md").write_text("---\ndepends_on:\n  - B\n---\n# Reference\n")
        self.cli("ref.md", "--no-prose")
        (self.root / "ids.csv").unlink()
        self.assertIn("graph.unknown-reference", self.cli("ref.md", "--no-prose", status=1).stdout)

    def test_deletion_only_reports_links_and_ids_broken_by_that_change(self) -> None:
        def git(*args: str) -> None:
            subprocess.run(["git", "-c", "user.email=test@example.invalid", "-c", "user.name=Test", *args], cwd=self.root, check=True)

        (self.root / "a.md").write_text("---\nid: A\n---\n# A\n")
        (self.root / "b.md").write_text("See [[A]], [A](a.md#topic), [old](missing.md) and `[](a.md)`.\n")
        (self.root / "unused.md").write_text("# Old\n")
        git("init", "-q")
        git("add", ".")
        git("commit", "-qm", "fixture")
        (self.root / "unused.md").unlink()
        self.cli("unused.md")
        (self.root / "a.md").unlink()
        for base in ("HEAD", "HEAD^"):
            if base == "HEAD^":
                git("commit", "-qam", "delete")
            issues = self.findings("a.md", "--base-sha", base, status=1)
            self.assertCountEqual([(Path(f["path"]).name, f["rule"]) for f in issues],
                                  [("b.md", "graph.unknown-reference"), ("b.md", "link.local")])

    def test_links_with_titles_references_and_code_examples(self) -> None:
        (self.root / "README.md").write_text("# Readme\n")
        (self.root / "doc.md").write_text('# Doc\n\n[Guide](README.md "Title")\n\n[Guide][r]\n\n[r]: README.md\n\n`![alt](url)`\n')
        self.cli("doc.md")
        (self.root / "README.md").unlink()
        issues = self.findings("doc.md", status=1)
        self.assertCountEqual([f["line"] for f in issues if f["rule"] == "link.local"], [3, 5])

    def test_manifest_errors_block_invalid_data(self) -> None:
        manifest = self.root / "documentation-manifest.json"
        (self.root / "data.json").write_text("[]\n")
        manifest.write_text("{}\n")
        self.assertIn("manifest.schema", self.cli("data.json", status=1).stdout)
        manifest.write_text('{"schema_version":1,"defaults":{"allowed_types":["markdown"],"require_owner":true},"directories":[]}\n')
        self.assertCountEqual([f["rule"] for f in self.findings("data.json", status=1)], ["manifest.type", "manifest.owner"])

    def test_invalid_data_reports_the_file_and_error(self) -> None:
        (self.root / "a.csv").write_text('name\n"unterminated\n')
        (self.root / "b.csv").write_text("name,age\nAlex\n")
        (self.root / "c.json").write_text("{\n")
        found = [(Path(f["path"]).name, f["rule"]) for f in self.findings(".", status=1)]
        self.assertCountEqual(found, [("a.csv", "csv.parse"), ("b.csv", "csv.width"), ("c.json", "json.parse")])

    def test_file_and_inline_text_ignore_examples_but_flag_prose(self) -> None:
        text = ('# Guide\n\nThe guide quotes "Experts believe this approach works" as a bad example.\n'
                "`Great question.` [Great question](https://example.com)\n\n    Great question.\n"
                "```text\nGreat question.\n```\n<!-- unslop-examples:start -->\nGreat question.\n<!-- unslop-examples:end -->\n"
                "😀 Great question.\n")
        (self.root / "guide.md").write_text(text)
        for args in (("guide.md",), ("--text", text)):
            issues = self.findings(*args, "--profile", "chat", status=1)
            self.assertCountEqual([(f["line"], f["rule"]) for f in issues],
                                  [(4, "prose.en.artifact.chat"), (13, "prose.en.artifact.chat")])
            issue = next(f for f in issues if f["line"] == 13)
            self.assertEqual((issue["column"], issue["range_unit"]), (3, "unicode-scalar"))
            self.assertEqual(issue["source_line"], "😀 Great question.")
            self.assertEqual(issue["profile"], "chat")
            self.assertTrue(issue["suggestion"])

    def test_paragraph_rules_skip_lists_and_tables(self) -> None:
        sentences = "它会校验权限。它会记录审计。它会发送指标。"
        dense = "Connector 调用、请求、响应、订阅、重连、审计、指标、追踪。"
        (self.root / "list.md").write_text(f"- {dense}\n" + "".join(f"{m} {sentences}\n" for m in ("-", "*", "+", "1.", "1)")))
        (self.root / "table.md").write_text("权限 | 审计 | 指标\n--- | --- | ---\n它会校验权限。 | 它会记录审计。 | 它会发送指标。\n")
        (self.root / "body.md").write_text(f"{sentences}\n\n{dense}\n")
        issues = self.findings(".")
        rules = {"prose.zh.adjacent.parallel", "prose.zh.enumeration.dense"}
        self.assertEqual({(Path(f["path"]).name, f["rule"]) for f in issues if f["rule"] in rules}, {("body.md", r) for r in rules})

    def test_only_valid_frontmatter_masks_prose_and_preserves_lines(self) -> None:
        (self.root / "valid.md").write_text("---\nname: example\ndescription: >-\n  Great question.\nmetadata:\n  version: 1\n---\n# Doc\n\nGreat question.\n")
        (self.root / "unknown.md").write_text("---\nversion: 3\ndescription: Great question.\n---\n# Doc\n")
        (self.root / "long.md").write_text("---\ndescription: Great question.\ntags:\n" + "  - tag\n" * 70 + "---\n# Doc\n")
        (self.root / "status.md").write_text("---\nstatus: current\n---\n# Doc\n")
        issues = self.findings(".", status=1)
        self.assertIn("frontmatter.status", {f["rule"] for f in issues})
        self.assertCountEqual([(Path(f["path"]).name, f["line"]) for f in issues if f["rule"] == "prose.en.artifact.chat"],
                              [("valid.md", 10), ("unknown.md", 3), ("long.md", 2)])

    def test_allowed_terms_are_exact_additive_and_limited_to_vocabulary(self) -> None:
        config = self.root / ".doc-guard.json"
        config.write_text('{"allowed_terms": "Harness"}\n')
        self.assertIn("config.allowlist", self.cli("--text", "Hello.", status=1).stdout)
        config.write_text('{"allowed_terms": ["robust", "Great question.", "Leverage"]}\n')
        text = "Harness coordinates agents. The robust service retries. We leverage the cache. Great question."
        self.assertIn("Harness", [f["evidence"] for f in self.findings("--text", text, status=1)])
        issues = self.findings("--text", text, "--allow-term", "Harness", status=1)
        self.assertEqual([f["evidence"] for f in issues if f["rule"] == "prose.en.lexicon.cliche"], ["leverage"])
        self.assertIn("prose.en.artifact.chat", {f["rule"] for f in issues})

    def test_unrelated_sentence_cannot_suppress_diction_warnings(self) -> None:
        text = ("We harness AI. The build is unstable. In the realm of storage, prices rose. "
                "The schoolmaster left. The farmer hung a harness beside the door. "
                "The schoolmaster rules his little realm.")
        issues = self.findings("--text", text)
        self.assertEqual([(f["evidence"], f["column"]) for f in issues if f["rule"] == "prose.en.lexicon.cliche"],
                         [(term, text.index(term) + 1) for term in ("harness", "realm")])

    def test_profile_changes_diction_warnings(self) -> None:
        text = "We leverage a robust solution. 该平台赋能千行百业。它像一位智慧的导师，指引方向。"
        for profile in ("technical", "article"):
            issues = self.findings("--text", text, "--profile", profile)
            rules = {f["rule"] for f in issues if f["severity"] == "warning"}
            self.assertIn("prose.en.lexicon.cliche", rules)
            self.assertIn("prose.zh.metaphor.ideal_persona", rules)
            self.assertEqual("prose.zh.lexicon.bureaucratic" in rules, profile == "article")

    def test_chinese_chatter_in_mixed_text_uses_chinese_rules(self) -> None:
        issues = self.findings("--text", "The database exports JSON. 希望这对你有所帮助！", status=1)
        issue = next(f for f in issues if f["rule"] == "prose.zh.artifact.chat")
        self.assertTrue(issue["rules_version"].startswith("zh-"))
        self.assertTrue(issue["suggestion"])

    def test_text_report_shows_location_source_and_suggestion(self) -> None:
        (self.root / "report.md").write_text("# Report\n\nGreat question. The script checks JSON files.\n")
        output = self.cli("report.md", status=1).stdout
        for field in ("report.md (3 lines", "3:1", "text: Great question.", "source: Great question. The script checks JSON files.", "suggestion:"):
            self.assertIn(field, output)
