from __future__ import annotations

import contextlib
import importlib.util
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("check_skill_drift", TOOLS / "check_skill_drift.py")
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


class SkillDriftTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.install = self.root / "install"
        skill = self.repo / "skills" / "demo"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("# Demo\n", encoding="utf-8")
        (skill / "reference.md").write_text("keep\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "add", "skills"], check=True)
        target = self.install / "demo"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("# Demo\n", encoding="utf-8")
        (target / "reference.md").write_text("keep\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_main(self) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = module.main(["--repo", str(self.repo), "--install-root", str(self.install)])
        return code, output.getvalue()

    def test_matching_copy_passes(self) -> None:
        code, output = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("0 drifted file(s)", output)

    def test_changed_tracked_file_is_drift(self) -> None:
        (self.install / "demo" / "reference.md").write_text("changed\n", encoding="utf-8")
        code, output = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("DRIFT:", output)

    def test_project_claude_copy_cannot_shadow_current_install(self) -> None:
        (self.repo / ".agents").mkdir()
        (self.repo / ".agents/skills").symlink_to(self.install, target_is_directory=True)
        stale = self.repo / ".claude/skills/demo/SKILL.md"
        stale.parent.mkdir(parents=True)
        stale.write_text("Always load before coding.\n", encoding="utf-8")
        (stale.parent / "reference.md").write_text("keep\n", encoding="utf-8")
        output = io.StringIO()
        with patch.dict("os.environ", HOME=str(self.root)), contextlib.redirect_stdout(output):
            code = module.main(["--repo", str(self.repo)])
        self.assertEqual(code, 1)
        self.assertIn(f"DRIFT: {stale.resolve()}", output.getvalue())

    def test_extra_local_file_is_ignored(self) -> None:
        (self.install / "demo" / "local.md").write_text("local only\n", encoding="utf-8")
        code, _ = self.run_main()
        self.assertEqual(code, 0)

    def test_missing_install_copy_is_skipped(self) -> None:
        empty = self.root / "empty"
        empty.mkdir()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = module.main(["--repo", str(self.repo), "--install-root", str(empty)])
        self.assertEqual(code, 0)
        self.assertIn("No install copies found", output.getvalue())

    def test_move_requires_new_file_and_removal_of_old_copy(self) -> None:
        (self.repo / "skills/demo/reference.md").rename(self.repo / "skills/demo/new.md")
        code, output = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("reference.md", output)
        self.assertIn("new.md", output)
        (self.install / "demo/reference.md").rename(self.install / "demo/new.md")
        self.assertEqual(self.run_main()[0], 0)


if __name__ == "__main__":
    unittest.main()
