from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("dead_code_candidates", TOOLS / "dead_code_candidates.py")
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)

SCHEMA_PATH = TOOLS / "dead-code-candidates.schema.json"


def valid_candidate() -> dict[str, Any]:
    return {
        "id": "DC-001",
        "kind": "unused-export",
        "path": "src/format.ts",
        "location": "formatLegacyDate (line 42)",
        "detector": {
            "tool": "ts-prune",
            "command": "npx ts-prune --error",
            "result": "src/format.ts:42 - formatLegacyDate",
        },
        "evidence": {
            "search_scope": ["src/", "config/", "content/", "test/"],
            "references": [],
            "callers": [],
            "dynamic_paths_checked": ["src/registry/plugins.ts dynamic import map"],
            "runtime_verification": "entry smoke test scheduled after approval",
        },
        "status": "candidate",
    }


class DeadCodeCandidatesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.schema = module.load_schema(SCHEMA_PATH)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_payload(self, payload: Any) -> Path:
        path = self.root / "candidates.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def run_cli(self, path: Path) -> tuple[int, str]:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = module.main([str(path)])
        return code, stdout.getvalue()

    def test_schema_file_loads(self) -> None:
        self.assertEqual(self.schema["type"], "object")
        self.assertIn("candidate", self.schema["$defs"])

    def test_valid_candidate_passes_and_is_not_deletion_proof(self) -> None:
        path = self.write_payload({"schema_version": 1, "candidates": [valid_candidate()]})
        code, output = self.run_cli(path)
        self.assertEqual(code, 0)
        self.assertIn("1 candidate(s) valid", output)
        self.assertIn("not deletion proof", output)
        self.assertEqual(module.validate(json.loads(path.read_text()), self.schema, self.schema), [])

    def test_static_finding_without_evidence_fails(self) -> None:
        candidate = valid_candidate()
        del candidate["evidence"]
        path = self.write_payload({"schema_version": 1, "candidates": [candidate]})
        code, output = self.run_cli(path)
        self.assertEqual(code, 1)
        self.assertIn("missing required property 'evidence'", output)

    def test_empty_search_scope_fails(self) -> None:
        candidate = valid_candidate()
        candidate["evidence"]["search_scope"] = []
        path = self.write_payload({"schema_version": 1, "candidates": [candidate]})
        code, output = self.run_cli(path)
        self.assertEqual(code, 1)
        self.assertIn("array must contain at least 1 item", output)

    def test_deletion_proof_claim_is_rejected(self) -> None:
        candidate = valid_candidate()
        candidate["deletion_proof"] = True
        path = self.write_payload({"schema_version": 1, "candidates": [candidate]})
        code, output = self.run_cli(path)
        self.assertEqual(code, 1)
        self.assertIn("additional property 'deletion_proof' is not allowed", output)

    def test_status_cannot_claim_deletion(self) -> None:
        candidate = valid_candidate()
        candidate["status"] = "deletion-proof"
        path = self.write_payload({"schema_version": 1, "candidates": [candidate]})
        code, output = self.run_cli(path)
        self.assertEqual(code, 1)
        self.assertIn("expected one of 'candidate', 'kept'", output)

    def test_unknown_kind_and_empty_list_fail(self) -> None:
        candidate = valid_candidate()
        candidate["kind"] = "unused-container"
        self.assertTrue(
            any(
                "unused-container" not in error and "expected one of" in error
                for error in module.validate(
                    {"schema_version": 1, "candidates": [candidate]}, self.schema, self.schema
                )
            )
        )
        errors = module.validate({"schema_version": 1, "candidates": []}, self.schema, self.schema)
        self.assertTrue(any("at least 1 item" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
