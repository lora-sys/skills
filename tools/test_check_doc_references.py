from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("check_doc_references", TOOLS / "check_doc_references.py")
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


class DocReferenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "docs").mkdir()
        (self.root / "tools").mkdir()
        (self.root / "tools" / "exists.py").write_text("parser.add_argument('--known')\n", encoding="utf-8")
        (self.root / "tools" / "run.sh").write_text("--go\n", encoding="utf-8")
        (self.root / "README.md").write_text("# Test\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def check(self, text: str) -> tuple[int, str]:
        (self.root / "README.md").write_text(text, encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = module.main(["--root", str(self.root), "README.md"])
        return code, output.getvalue()

    def test_existing_paths_and_commands_pass(self) -> None:
        code, output = self.check("`docs/`\n\n```bash\npython3 tools/exists.py --known\n```\n")
        self.assertEqual(code, 0, output)

    def test_missing_inline_path_fails(self) -> None:
        code, output = self.check("`tools/missing.py`\n")
        self.assertEqual(code, 1)
        self.assertIn("missing path: tools/missing.py", output)

    def test_missing_command_entrypoint_fails(self) -> None:
        code, output = self.check("```bash\npython3 tools/missing.py --check\n```\n")
        self.assertEqual(code, 1)
        self.assertIn("missing command entrypoint: tools/missing.py", output)

    def test_removed_flag_fails(self) -> None:
        code, output = self.check("```bash\npython3 tools/exists.py --removed\n```\n")
        self.assertEqual(code, 1)
        self.assertIn("flag --removed not found", output)

    def test_shell_entrypoint_and_flag_pass(self) -> None:
        code, output = self.check("```bash\ntools/run.sh --go\n```\n")
        self.assertEqual(code, 0, output)

    def test_placeholders_are_skipped(self) -> None:
        code, output = self.check("`skills/<name>/SKILL.md`\n\n```bash\nnpx skills add lora-sys/skills --skill '*' --global\n```\n")
        self.assertEqual(code, 0, output)

    def test_directory_reference_is_not_command(self) -> None:
        code, output = self.check("`tools/`\n")
        self.assertEqual(code, 0, output)


if __name__ == "__main__":
    unittest.main()
