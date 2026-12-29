from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import skill_audit as audit_module


class CleanupPromptTests(unittest.TestCase):
    def test_user_prompt_is_verbatim_and_has_one_source(self) -> None:
        root = Path(__file__).resolve().parents[1]
        source = root / "skills/lora-mode/playbooks/code-cleanup.md"
        blocks = re.findall(r"```text\n(.*?)\n```", source.read_text(), re.DOTALL)
        digest = "134b670f3199408fccba30269cd76f453a46fa7e636c8b50410235905cf3b634"
        matches = [block for block in blocks if hashlib.sha256(block.encode()).hexdigest() == digest]
        self.assertEqual(len(matches), 1, "the user-supplied prompt must remain verbatim")
        prompt = matches[0]
        paths = subprocess.check_output(["git", "grep", "-IlzF", "-e", prompt.splitlines()[0]], cwd=root, text=True)
        copies = [root / p for p in paths.split("\0") if p and prompt in (root / p).read_text()]
        self.assertEqual(copies, [source])


class SkillAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.policy = {
            "budgets": {"AGENTS.md": {"max_lines": 3}},
            "duplicate_scope": ["AGENTS.md"],
            "documentation": [],
        }
        self.policy_path = self.root / "policy.json"
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.write("skills/example/SKILL.md", "---\nname: example\ndescription: Test example skill.\n---\n# Example\n")
        self.write("AGENTS.md", "# Test rules\n")

    def write(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def rules(self) -> list[str]:
        return [item.rule for item in audit_module.audit(self.root, self.policy_path)]

    def test_single_skill_audit_ignores_unrelated_errors_but_checks_its_own_links(self) -> None:
        self.write("skills/broken/SKILL.md", "invalid")
        self.write("README.md", "[broken](missing.md)")
        self.policy["documentation"].append("README.md")
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.assertEqual(audit_module.audit(self.root, self.policy_path, skill="example"), [])
        self.write("skills/example/references/guide.md", "[broken](missing.md)")
        findings = audit_module.audit(self.root, self.policy_path, skill="example")
        self.assertEqual([item.rule for item in findings], ["local-link"])
        self.assertIn("frontmatter", self.rules())

    def test_single_skill_audit_rejects_missing_skill_and_paths(self) -> None:
        for name in ("unknown", "../skills/example", ""):
            with self.subTest(name=name):
                findings = audit_module.audit(self.root, self.policy_path, skill=name)
                self.assertEqual([item.rule for item in findings], ["unknown-skill"])

    def test_accepts_valid_skill_and_reference(self) -> None:
        self.write("skills/example/references/guide.md", "Read `playbooks/run.md`.\n")
        self.write("skills/example/playbooks/run.md", "# Run\n")
        self.assertEqual(self.rules(), [])

    def test_accepts_anchored_inline_reference(self) -> None:
        self.write("skills/example/references/guide.md", "# Guide\n")
        self.write(
            "skills/example/SKILL.md",
            "---\nname: example\ndescription: Test example skill.\n---\nRead `references/guide.md#setup`.\n",
        )
        self.assertEqual(self.rules(), [])

    def test_rejects_name_mismatch_and_missing_reference(self) -> None:
        self.write(
            "skills/example/SKILL.md",
            "---\nname: other\ndescription: Test example skill.\n---\nRead `references/missing.md`.\n",
        )
        self.assertEqual(self.rules(), ["name-match", "inline-reference"])

    def test_reports_missing_entry_and_checks_remaining_resources(self) -> None:
        (self.root / "skills/example/SKILL.md").unlink()
        self.write("skills/example/references/guide.md", "Read `playbooks/missing.md`.\n")
        self.assertEqual(self.rules(), ["missing-entry", "inline-reference"])

    def test_ignores_templates_fences_and_remote_links(self) -> None:
        self.write(
            "skills/example/SKILL.md",
            "---\nname: example\ndescription: Test example skill.\n---\n"
            "`../<name>/SKILL.md`\n```md\n`references/example.md`\n```\n"
            "[remote](https://example.com) [anchor](#example)\n",
        )
        self.assertEqual(self.rules(), [])

    def write_lora_mode(self, route: str) -> None:
        self.write(
            "skills/lora-mode/SKILL.md",
            "---\nname: lora-mode\ndescription: Test routing skill.\n---\n"
            f"- 测试 → {route}\n",
        )
        self.write("skills/lora-mode/playbooks/takeover.md", "# Takeover\n")

    def test_routes_require_qualified_internal_and_external_targets(self) -> None:
        self.write_lora_mode("`playbooks/takeover.md`、`skill:example`")
        self.assertEqual(self.rules(), [])
        for target in ("takeover", "modernize", "example"):
            with self.subTest(target=target):
                self.write_lora_mode(f"`{target}`")
                self.assertIn("lora-mode-resolution", self.rules())

    def test_step_reference_must_fit_the_target(self) -> None:
        self.write("skills/lora-mode/playbooks/run.md", "# Run\n\n1. **One.** x\n2. **Two.** y\n")
        self.write_lora_mode("`playbooks/run.md` 步骤 1–2。")
        self.assertEqual(self.rules(), [])
        self.write_lora_mode("`playbooks/run.md` 步骤 2–3。")
        self.assertEqual(self.rules(), ["step-reference"])

    def test_checks_routing_matrix_targets(self) -> None:
        self.write_lora_mode("`playbooks/takeover.md`")
        self.write(
            "skills/lora-mode/references/routing-matrix.md",
            "| Task | Route |\n|---|---|\n| 接手 | `takeover` |\n",
        )
        self.assertIn("lora-mode-resolution", self.rules())

    def test_checks_playbook_handoffs(self) -> None:
        self.write_lora_mode("`playbooks/takeover.md`")
        self.write("skills/lora-mode/playbooks/pr-babysit.md", "# Babysit\n")
        self.write("skills/lora-mode/references/guide.md", "# Guide\n")
        path = "skills/lora-mode/playbooks/pr-open.md"
        self.write(path, "可用 `skill:frontend-design`，交给 `playbooks/pr-babysit.md`。\n")
        self.assertEqual(self.rules(), [])
        for target in ("pr-babysit", "pr-babysit.md", "../references/guide.md", "references/missing.md",
                       "example", "skill:missing-skill"):
            with self.subTest(target=target):
                self.write(path, f"交给 `{target}`。\n")
                self.assertIn("lora-mode-resolution", self.rules())

    def test_rejects_missing_markdown_link(self) -> None:
        self.write("skills/example/SKILL.md", "---\nname: example\ndescription: Test example skill.\n---\n[missing](references/missing.md)\n")
        self.assertIn("local-link", self.rules())

    def test_budgets_measure_lines_and_utf8_bytes_separately(self) -> None:
        self.policy["budgets"]["AGENTS.md"] = {"max_lines": 2, "max_bytes": 6}
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.write("AGENTS.md", "中文")
        self.assertEqual(self.rules(), [])
        self.write("AGENTS.md", "中文\n")
        self.assertEqual(self.rules(), ["byte-budget"])
        self.write("AGENTS.md", "a\nb\nc\n")
        self.assertEqual(self.rules(), ["line-budget"])

    def test_detects_tracked_artifacts(self) -> None:
        self.write("skills/example/__pycache__/helper.pyc", "cached")
        self.write("skills/example/.DS_Store", "finder metadata")
        subprocess.run(["git", "add", "-f", "skills"], cwd=self.root, check=True)
        self.assertEqual(self.rules().count("tracked-artifact"), 2)

    def test_mirror_protection_covers_commits_renames_and_local_changes(self) -> None:
        def commit(message: str) -> None:
            subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                            "commit", "-qm", message], cwd=self.root, check=True)

        moved = self.write("skills/oil-ui/SKILL.md", "base\n")
        self.write("skills/oil-frontend/SKILL.md", "base\n")
        self.write("skills/oil-ui/page.md", "base\n")
        commit("base")
        moved.rename(self.root / "backup.md")
        self.write("skills/oil-frontend/SKILL.md", "committed\n")
        commit("update mirrors")
        self.write("skills/oil-ui/page.md", "local\n")
        self.write("skills/oil-ui/extra.md", "new file\n")
        self.write("skills/example/other.md", "unrelated\n")
        findings = audit_module.audit(self.root, self.policy_path, "HEAD^")
        self.assertEqual({item.path for item in findings if item.rule == "mirror-change"}, {
            "skills/oil-ui/SKILL.md", "skills/oil-frontend/SKILL.md", "skills/oil-ui/page.md", "skills/oil-ui/extra.md",
        })

    def test_detects_duplicate_statement_across_globs(self) -> None:
        statement = "- This repeated lazy instruction is deliberately long enough for duplicate detection."
        self.write("skills/example/playbooks/one.md", statement + "\n")
        self.write("skills/example/playbooks/two.md", statement + "\n")
        self.policy["duplicate_globs"] = ["skills/example/playbooks/*.md"]
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.assertEqual(self.rules(), ["duplicate-statement"])

    def test_reports_missing_configured_documentation(self) -> None:
        self.policy["documentation"].append("docs/missing.md")
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.assertEqual(self.rules(), ["missing-documentation"])


if __name__ == "__main__":
    unittest.main()
