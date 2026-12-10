from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
SPEC = importlib.util.spec_from_file_location("skill_audit", TOOLS / "skill_audit.py")
audit_module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = audit_module
SPEC.loader.exec_module(audit_module)


class SkillAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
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

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def rules(self) -> list[str]:
        return [item.rule for item in audit_module.audit(self.root, self.policy_path)]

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

    def test_rejects_unqualified_internal_route(self) -> None:
        self.write_lora_mode("`takeover`")
        self.assertIn("lora-mode-resolution", self.rules())

    def test_rejects_unqualified_external_route(self) -> None:
        self.write_lora_mode("`modernize`")
        self.assertIn("lora-mode-resolution", self.rules())

    def write_packaged_skill(self, name: str) -> None:
        self.write(
            f"skills/{name}/SKILL.md",
            f"---\nname: {name}\ndescription: Test {name} skill.\n---\n# {name}\n",
        )

    def test_accepts_qualified_routes(self) -> None:
        self.write_packaged_skill("modernize")
        self.write_lora_mode("`playbooks/takeover.md`、`skill:modernize`")
        self.assertEqual(self.rules(), [])

    def test_accepts_existing_step_reference(self) -> None:
        self.write(
            "skills/lora-mode/SKILL.md",
            "---\nname: lora-mode\ndescription: Test routing skill.\n---\n"
            "见 `playbooks/run.md` 步骤 1–2。\n",
        )
        self.write("skills/lora-mode/playbooks/run.md", "# Run\n\n1. **One.** x\n2. **Two.** y\n")
        self.assertEqual(self.rules(), [])

    def test_rejects_step_reference_beyond_target(self) -> None:
        self.write(
            "skills/lora-mode/SKILL.md",
            "---\nname: lora-mode\ndescription: Test routing skill.\n---\n"
            "见 `playbooks/run.md` 步骤 2–3。\n",
        )
        self.write("skills/lora-mode/playbooks/run.md", "# Run\n\n1. **One.** x\n2. **Two.** y\n")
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
        self.write("skills/lora-mode/playbooks/pr-open.md", "交给 `pr-babysit`。\n")
        self.write("skills/lora-mode/playbooks/pr-babysit.md", "# Babysit\n")
        self.assertIn("lora-mode-resolution", self.rules())

    def test_rejects_missing_internal_target(self) -> None:
        self.write_lora_mode("`playbooks/takeover.md`")
        self.write("skills/lora-mode/playbooks/pr-open.md", "读 `references/missing.md`。\n")
        self.assertIn("lora-mode-resolution", self.rules())

    def test_rejects_missing_packaged_skill(self) -> None:
        self.write_lora_mode("`playbooks/takeover.md`")
        self.write("skills/lora-mode/playbooks/pr-open.md", "用 `skill:missing-skill`。\n")
        self.assertIn("lora-mode-resolution", self.rules())

    def test_accepts_optional_frontend_design(self) -> None:
        self.write_lora_mode("`playbooks/takeover.md`")
        self.write("skills/lora-mode/playbooks/pr-open.md", "可用 `skill:frontend-design`。\n")
        self.assertEqual(self.rules(), [])

    def test_rejects_bare_internal_filename(self) -> None:
        self.write_lora_mode("`playbooks/takeover.md`")
        self.write("skills/lora-mode/playbooks/pr-open.md", "交给 `pr-babysit.md`。\n")
        self.write("skills/lora-mode/playbooks/pr-babysit.md", "# Babysit\n")
        self.assertIn("lora-mode-resolution", self.rules())

    def test_rejects_parent_relative_reference(self) -> None:
        self.write_lora_mode("`playbooks/takeover.md`")
        self.write("skills/lora-mode/references/guide.md", "# Guide\n")
        self.write("skills/lora-mode/playbooks/pr-open.md", "读 `../references/guide.md`。\n")
        self.assertIn("lora-mode-resolution", self.rules())

    def test_rejects_bare_packaged_skill_token(self) -> None:
        self.write_packaged_skill("file-upload")
        self.write_lora_mode("`playbooks/takeover.md`")
        self.write("skills/lora-mode/playbooks/pr-open.md", "用 `file-upload` 上传。\n")
        self.assertIn("lora-mode-resolution", self.rules())

    def test_rejects_missing_markdown_link(self) -> None:
        self.write("skills/example/SKILL.md", "---\nname: example\ndescription: Test example skill.\n---\n[missing](references/missing.md)\n")
        self.assertIn("local-link", self.rules())

    def test_detects_budget_and_duplicate_statement(self) -> None:
        statement = "- This repeated resident instruction is deliberately long enough for duplicate detection."
        self.write("AGENTS.md", statement + "\n" + statement + "\n" + statement + "\n" + statement + "\n")
        self.write("CLAUDE.md", statement + "\n")
        self.policy["duplicate_scope"].append("CLAUDE.md")
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.assertEqual(self.rules(), ["line-budget", "duplicate-statement", "duplicate-statement", "duplicate-statement", "duplicate-statement"])

    def test_detects_tracked_cache_artifact(self) -> None:
        path = self.write("skills/example/__pycache__/helper.pyc", "cached")
        subprocess.run(["git", "add", "-f", str(path)], cwd=self.root, check=True)
        self.assertIn("tracked-artifact", self.rules())

    def test_detects_tracked_ds_store(self) -> None:
        path = self.write("skills/example/.DS_Store", "finder metadata")
        subprocess.run(["git", "add", "-f", str(path)], cwd=self.root, check=True)
        self.assertIn("tracked-artifact", self.rules())

    def test_rejects_manual_mirror_change(self) -> None:
        self.write("skills/oil-ui/SKILL.md", "base\n")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "base"],
            cwd=self.root,
            check=True,
        )
        base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()
        self.write("skills/oil-ui/SKILL.md", "manual change\n")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "mirror change"],
            cwd=self.root,
            check=True,
        )
        rules = [item.rule for item in audit_module.audit(self.root, self.policy_path, base)]
        self.assertIn("mirror-change", rules)
    def test_rejects_mirror_rename_outside_mirror(self) -> None:
        self.write("skills/oil-ui/SKILL.md", "base\n")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "base"],
            cwd=self.root,
            check=True,
        )
        base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()
        (self.root / "skills/oil-ui-backup").mkdir()
        subprocess.run(
            ["git", "mv", "skills/oil-ui/SKILL.md", "skills/oil-ui-backup/SKILL.md"],
            cwd=self.root,
            check=True,
        )
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "rename mirror"],
            cwd=self.root,
            check=True,
        )
        rules = [item.rule for item in audit_module.audit(self.root, self.policy_path, base)]
        self.assertIn("mirror-change", rules)

    def test_rejects_uncommitted_mirror_change(self) -> None:
        self.write("skills/oil-ui/SKILL.md", "base\n")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "base"],
            cwd=self.root,
            check=True,
        )
        base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()
        self.write("skills/oil-ui/SKILL.md", "uncommitted change\n")
        rules = [item.rule for item in audit_module.audit(self.root, self.policy_path, base)]
        self.assertIn("mirror-change", rules)

    def test_detects_duplicate_statement_across_globs(self) -> None:
        statement = "- This repeated lazy instruction is deliberately long enough for duplicate detection."
        self.write("skills/example/playbooks/one.md", statement + "\n")
        self.write("skills/example/playbooks/two.md", statement + "\n")
        self.policy["duplicate_globs"] = ["skills/example/playbooks/*.md"]
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.assertEqual(self.rules(), ["duplicate-statement"])

    def test_rejects_untracked_mirror_file(self) -> None:
        self.write("skills/oil-ui/SKILL.md", "base\n")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "base"],
            cwd=self.root,
            check=True,
        )
        base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()
        self.write("skills/oil-ui/extra.md", "untracked mirror file\n")
        rules = [item.rule for item in audit_module.audit(self.root, self.policy_path, base)]
        self.assertIn("mirror-change", rules)

    def test_reports_missing_configured_documentation(self) -> None:
        self.policy["documentation"].append("docs/missing.md")
        self.policy_path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.assertEqual(self.rules(), ["missing-documentation"])


REPO = Path(__file__).resolve().parents[1]
PROMPT_SHA = "134b670f3199408fccba30269cd76f453a46fa7e636c8b50410235905cf3b634"
PROMPT_LEN = 1821


class DocumentationPromptTests(unittest.TestCase):
    def prompt(self) -> str:
        path = REPO / "skills/lora-mode/playbooks/code-cleanup.md"
        match = re.search(r"```text\n(.*?)\n```", path.read_text(encoding="utf-8"), re.DOTALL)
        self.assertIsNotNone(match)
        return match.group(1)

    def test_prompt_is_verbatim(self) -> None:
        prompt = self.prompt()
        self.assertEqual(len(prompt), PROMPT_LEN)
        self.assertEqual(hashlib.sha256(prompt.encode()).hexdigest(), PROMPT_SHA)

    def test_prompt_has_one_tracked_copy(self) -> None:
        prompt = self.prompt()
        listed = subprocess.run(
            ["git", "ls-files", "-z"], cwd=REPO, check=True, capture_output=True
        ).stdout.split(b"\0")
        hits = []
        for raw in listed:
            if not raw:
                continue
            path = REPO / raw.decode()
            try:
                text = path.read_text(encoding="utf-8")
            except (FileNotFoundError, UnicodeDecodeError, IsADirectoryError):
                continue
            if prompt in text:
                hits.append(path.relative_to(REPO).as_posix())
        self.assertEqual(hits, ["skills/lora-mode/playbooks/code-cleanup.md"])


if __name__ == "__main__":
    unittest.main()