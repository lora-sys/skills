from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("check_temporary_code", TOOLS / "check_temporary_code.py")
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)

ANNOTATION_PREFIX = "TEM" + "P"


def annotation(
    kind: str,
    issue: str = "#123",
    expires: str = "2099-01-01",
    delete_when: str = "issue closes",
) -> str:
    return f"{ANNOTATION_PREFIX}({kind}) issue={issue}; expires={expires}; delete-when={delete_when}"


class TemporaryCodeCheckerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, relative: str, content: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_cli(self, *args: str) -> tuple[int, str]:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = module.main([str(self.root), *args])
        return code, stdout.getvalue()

    def test_clean_annotated_fixture_passes(self) -> None:
        self.write(
            "src/annotated_sample.py",
            f"# {annotation('debug-output', delete_when='debug issue closed')}\n"
            + "break" + "point()\n"
            + f"# {annotation('compat-layer', delete_when='callers migrated')}\n"
            + "def legacy_" + "compat(value):\n"
            + "    return value\n"
            + f"# {annotation('feature-flag', delete_when='rollout completes')}\n"
            + "FEATURE" + "_NEW_NAV = True\n",
        )
        self.write(
            "scripts/scratch_report.py",
            f"# {annotation('one-off-script', delete_when='migration done')}\n"
            + "print('report')\n",
        )
        findings = module.audit([self.root], today=dt.date(2026, 1, 1))
        self.assertEqual(findings, [])
        code, output = self.run_cli("--today", "2026-01-01")
        self.assertEqual(code, 0)
        self.assertIn("0 temporary-code findings", output)

    def test_ignores_agent_install_copies(self) -> None:
        self.write(".agents/skills/example/scratch_debug.py", "break" + "point()\n")
        self.assertEqual(module.audit([self.root], today=dt.date(2026, 1, 1)), [])

    def test_flags_unannotated_constructs(self) -> None:
        self.write("src/debug_leftover.py", "break" + "point()\n")
        self.write("src/debug_print.py", "print" + "('DEBUG state', 1)\n")
        self.write("web/log.js", "console." + "debug('state')\n")
        self.write("src/legacy_adapter.py", "def legacy_" + "compat(value):\n    return value\n")
        self.write("src/toggle.py", "FEATURE" + "_NEW_NAV = True\n")
        self.write("web/cursor.ts", "debug" + "ger;\nexport const x = 1\n")
        self.write("scripts/scratch_report.py", "print('report')\n")
        self.write("src/old_api.py", "# " + "compat: old client support\n")
        findings = module.audit([self.root], today=dt.date(2026, 1, 1))
        codes = sorted({finding.code for finding in findings})
        self.assertEqual(
            codes,
            ["compat-layer", "debug-output", "feature-flag", "one-off-script"],
        )
        by_code: dict[str, list[module.Finding]] = {}
        for finding in findings:
            by_code.setdefault(finding.code, []).append(finding)
        self.assertEqual(len(by_code["debug-output"]), 4)
        self.assertEqual(len(by_code["compat-layer"]), 2)
        self.assertEqual(len(by_code["feature-flag"]), 1)
        self.assertEqual(by_code["one-off-script"][0].line, 1)

    def test_invalid_annotation_fails(self) -> None:
        self.write(
            "src/invalid.py",
            f"# {ANNOTATION_PREFIX}(debug-output) issue=#12; expires=; delete-when=\n"
            + f"# {annotation('mystery-kind', issue='123')}\n",
        )
        findings = module.audit([self.root], today=dt.date(2026, 1, 1))
        messages = "\n".join(finding.message for finding in findings)
        self.assertIn("missing expires", messages)
        self.assertIn("missing delete-when", messages)
        self.assertIn("unknown kind", messages)
        self.assertIn("invalid issue", messages)
        self.assertTrue(all(finding.code == "temp-invalid" for finding in findings))

    def test_expired_annotation_fails(self) -> None:
        self.write(
            "src/expired.py",
            f"# {annotation('debug-output', expires='2025-12-31')}\n"
            + "break" + "point()\n",
        )
        findings = module.audit([self.root], today=dt.date(2026, 1, 1))
        self.assertEqual([finding.code for finding in findings], ["temp-expired"])
        self.assertIn("2025-12-31", findings[0].message)

    def test_wrong_kind_header_does_not_cover_one_off_script(self) -> None:
        self.write(
            "scripts/oneoff_cleanup.py",
            f"# {annotation('debug-output')}\nprint('one off')\n",
        )
        findings = module.audit([self.root], today=dt.date(2026, 1, 1))
        self.assertEqual([finding.code for finding in findings], ["one-off-script"])

    def test_cli_returns_one_on_violation(self) -> None:
        self.write("src/debug_leftover.py", "break" + "point()\n")
        code, output = self.run_cli("--today", "2026-01-01")
        self.assertEqual(code, 1)
        self.assertIn("temporary-code finding", output)


if __name__ == "__main__":
    unittest.main()
