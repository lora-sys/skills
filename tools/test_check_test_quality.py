from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("check_test_quality", TOOLS / "check_test_quality.py")
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


class TestQualityCheckerTests(unittest.TestCase):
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

    def run_cli(self, *paths: Path) -> tuple[int, str]:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = module.main([str(path) for path in paths])
        return code, stdout.getvalue()

    def test_flags_python_test_reading_source_and_asserting_substring(self) -> None:
        self.write(
            "test_widget.py",
            "from pathlib import Path\n\n"
            "def test_source():\n"
            "    text = (Path(__file__).parent / 'src' / 'widget.py').read_text()\n"
            "    assert 'def widget' in text\n",
        )
        findings = module.audit([self.root])
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].line, 5)
        self.assertIn("widget.py", findings[0].message)

    def test_flags_unittest_equality_on_open_source(self) -> None:
        self.write(
            "test_open_source.py",
            "class WidgetTests:\n"
            "    def test_open(self):\n"
            "        with open('src/app.js', encoding='utf-8') as handle:\n"
            "            source = handle.read()\n"
            "        self.assertEqual(source, 'export const app = 1')\n",
        )
        findings = module.audit([self.root])
        self.assertEqual([finding.line for finding in findings], [5])

    def test_flags_js_test_reading_component_source(self) -> None:
        self.write(
            "icon.test.mjs",
            "import assert from 'node:assert/strict'\n"
            "import { readFile } from 'node:fs/promises'\n"
            "const icon = await readFile(new URL('../src/components/Icon.astro', import.meta.url), 'utf8')\n"
            "test('icon has arrow symbol', () => {\n"
            "  assert.match(icon, /arrow-right/)\n"
            "})\n",
        )
        findings = module.audit([self.root])
        self.assertEqual(len(findings), 1)
        self.assertIn("Icon.astro", findings[0].message)
        self.assertEqual(findings[0].line, 5)

    def test_clean_behavior_tests_pass(self) -> None:
        self.write(
            "test_behavior.py",
            "from app.labels import build_label\n\n"
            "def test_build_label():\n"
            "    assert build_label('save') == 'Save'\n",
        )
        self.write(
            "label.test.mjs",
            "import assert from 'node:assert/strict'\n"
            "import { buildLabel } from '../src/labels.js'\n"
            "test('builds a label', () => {\n"
            "  assert.equal(buildLabel('save'), 'Save')\n"
            "})\n",
        )
        self.assertEqual(module.audit([self.root]), [])
        code, output = self.run_cli(self.root)
        self.assertEqual(code, 0)
        self.assertIn("0 test-quality findings", output)

    def test_js_read_scope_does_not_leak_between_tests(self) -> None:
        self.write(
            "scope.test.mjs",
            "import fs from 'node:fs';\n"
            "test('first', () => {\n"
            "  const source = fs.readFileSync('src/app.ts', 'utf8');\n"
            "  assert.ok(source.includes('app'));\n"
            "});\n"
            "test('second', () => {\n"
            "  assert.ok(source.includes('app'));\n"
            "});\n",
        )
        findings = module.audit([self.root])
        self.assertEqual(len(findings), 1)
        self.assertIn("src/app.ts", findings[0].message)

    def test_ignores_agent_install_copies(self) -> None:
        self.write(
            ".agents/skills/example/test_bad.py",
            "from pathlib import Path\n"
            "def test_bad():\n"
            "    source = Path('src/app.py').read_text()\n"
            "    assert 'app' in source\n",
        )
        self.assertEqual(module.audit([self.root]), [])

    def test_generator_target_with_marker_is_allowed(self) -> None:
        self.write(
            "test_generator_output.py",
            "from pathlib import Path\n\n"
            "def test_generated_parser():\n"
            "    # test-quality: allow generator - generated parser is the product\n"
            "    output = Path('generated/parser.py').read_text()\n"
            "    assert 'class Parser' in output\n",
        )
        self.write(
            "generated.test.mjs",
            "import assert from 'node:assert/strict'\n"
            "import { readFile } from 'node:fs/promises'\n"
            "test('generated module', async () => {\n"
            "  // test-quality: allow generator - generated module is the product\n"
            "  const output = await readFile('src/generated/schema.ts', 'utf8')\n"
            "  assert.match(output, /export const schema/)\n"
            "})\n",
        )
        self.assertEqual(module.audit([self.root]), [])

    def test_flags_js_equality_on_source_string(self) -> None:
        self.write(
            "label.spec.ts",
            "import assert from 'node:assert/strict'\n"
            "import { readFileSync } from 'node:fs'\n"
            "const label = readFileSync(new URL('../src/label.ts', import.meta.url), 'utf8')\n"
            "test('label text', () => {\n"
            "  assert.strictEqual(label, 'export const label = 1')\n"
            "})\n",
        )
        findings = module.audit([self.root])
        self.assertEqual(len(findings), 1)
        self.assertIn("label.ts", findings[0].message)

    def test_numeric_derivation_from_source_is_not_string_assertion(self) -> None:
        self.write(
            "size.test.mjs",
            "import assert from 'node:assert/strict'\n"
            "import { readFile } from 'node:fs/promises'\n"
            "const text = await readFile(new URL('../src/report.ts', import.meta.url), 'utf8')\n"
            "test('derives line length', () => {\n"
            "  assert.equal(text.split('\\n')[0].length, 12)\n"
            "})\n",
        )
        self.assertEqual(module.audit([self.root]), [])

    def test_allowed_marker_kinds_exempt_code_reads(self) -> None:
        self.write(
            "test_configured_source.py",
            "from pathlib import Path\n\n"
            "def test_config_module():\n"
            "    # test-quality: allow config - config module is the product\n"
            "    config = Path('src/settings.py').read_text()\n"
            "    assert 'DEBUG' in config\n",
        )
        self.write(
            "template.test.mjs",
            "import assert from 'node:assert/strict'\n"
            "import { readFile } from 'node:fs/promises'\n"
            "test('template text', async () => {\n"
            "  // test-quality: allow text-artifact - template text is the product\n"
            "  const template = await readFile('src/greeting.js', 'utf8')\n"
            "  assert.match(template, /Hello/)\n"
            "})\n",
        )
        self.assertEqual(module.audit([self.root]), [])

    def test_config_and_text_artifact_targets_are_allowed(self) -> None:
        self.write(
            "test_artifacts.py",
            "import json\n"
            "from pathlib import Path\n\n"
            "def test_config_defaults():\n"
            "    data = json.loads(Path('config/site.json').read_text())\n"
            "    assert 'title' in data\n\n"
            "def test_docs_contain_setup():\n"
            "    docs = Path('docs/setup.md').read_text()\n"
            "    assert 'Install' in docs\n",
        )
        self.assertEqual(module.audit([self.root]), [])

    def test_allow_marker_without_reason_does_not_exempt(self) -> None:
        self.write(
            "test_missing_reason.py",
            "from pathlib import Path\n\n"
            "def test_generated():\n"
            "    # test-quality: allow generator\n"
            "    source = Path('generated/parser.py').read_text()\n"
            "    assert 'Parser' in source\n",
        )
        findings = module.audit([self.root])
        self.assertEqual(len(findings), 1)
        self.assertIn("test-quality", findings[0].message)

    def test_cli_returns_one_on_violation(self) -> None:
        bad = self.write(
            "test_bad.py",
            "from pathlib import Path\n"
            "def test_bad():\n"
            "    source = Path('src/app.py').read_text()\n"
            "    assert 'app' in source\n",
        )
        code, output = self.run_cli(bad)
        self.assertEqual(code, 1)
        self.assertIn("test-quality finding", output)


if __name__ == "__main__":
    unittest.main()
