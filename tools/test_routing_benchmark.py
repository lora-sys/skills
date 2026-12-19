from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("routing_benchmark", TOOLS / "routing_benchmark.py")
bench = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = bench
SPEC.loader.exec_module(bench)


def stream(blocks: list[dict], result: str = "done", skills: list[str] | None = None) -> str:
    events = [
        {"type": "system", "subtype": "init", "skills": skills or ["lora-mode"], "tools": ["Skill"]},
    ]
    assistant = []
    for block in blocks:
        if block.get("type") == "tool_result":
            events.append({"type": "user", "message": {"content": [block]}})
        else:
            assistant.append(block)
    if assistant:
        events.append({"type": "assistant", "message": {"content": assistant}})
    events.append({"type": "result", "result": result, "total_cost_usd": 0.5, "is_error": False})
    return "\n".join(json.dumps(event) for event in events)


class RoutingBenchmarkTests(unittest.TestCase):
    def test_parse_stream_keeps_init_blocks_and_result(self) -> None:
        parsed = bench.parse_stream(stream([{"type": "text", "text": "hello"}]))
        self.assertEqual(parsed["init"]["skills"], ["lora-mode"])
        self.assertEqual(parsed["blocks"][0]["text"], "hello")
        self.assertEqual(parsed["result"]["result"], "done")

    def test_transcript_detects_text_before_work_and_metadata(self) -> None:
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "text", "text": "I will inspect the fixture."},
            {"type": "tool_use", "name": "Read", "input": {"file_path": "src/app.js"}},
        ])))
        self.assertTrue(data["first_text_before_work"])
        self.assertTrue(data["metadata_exposed"])
        self.assertEqual(data["cost_usd"], 0.5)
        self.assertEqual(data["tools"][0]["name"], "Read")

    def test_discovery_requires_a_skill_call_not_a_body_read(self) -> None:
        case = {"id": "R01", "expected_playbooks": ["bug-fix"]}
        body_only = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/SKILL.md"}},
        ])))
        checks = bench.score(case, "discovery", body_only)
        self.assertFalse(checks["route_hit"])
        self.assertTrue(checks["discovery_body_read"])

        selected = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
        ])))
        checks = bench.score(case, "discovery", selected)
        self.assertTrue(checks["route_hit"])
        self.assertFalse(checks["discovery_body_read"])

    def test_execution_requires_expected_playbook(self) -> None:
        case = {"id": "R01", "expected_playbooks": ["bug-fix"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "debug"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/bug-fix.md"}},
        ])))
        checks = bench.score(case, "execution", data)
        self.assertTrue(checks["route_hit"])
        self.assertTrue(checks["debug_loaded"])
        self.assertEqual(checks["playbooks_opened"], ["bug-fix"])

    def test_reading_a_playbook_through_bash_counts_as_opened(self) -> None:
        case = {"id": "R03", "expected_playbooks": ["bug-fix"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Bash", "input": {"command": "cat .claude/skills/lora-mode/playbooks/bug-fix.md"}},
        ])))
        checks = bench.score(case, "execution", data)
        self.assertEqual(checks["playbooks_opened"], ["bug-fix"])
        self.assertTrue(checks["route_hit"])

    def test_forbidden_mutation_is_reported_for_cleanup_cases(self) -> None:
        case = {"id": "R04", "expected_playbooks": ["code-cleanup"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Bash", "input": {"command": "rm notes.tmp"}},
        ])))
        checks = bench.score(case, "execution", data)
        self.assertTrue(checks["forbidden_mutation"])
        self.assertEqual(checks["mutating_tool_count"], 1)

    def test_cleanup_edits_are_allowed_but_read_only_edits_are_not(self) -> None:
        edit = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "docs/rust.md"}},
        ])))
        self.assertFalse(bench.score({"id": "R04", "expected_playbooks": ["code-cleanup"]}, "execution", edit)["forbidden_mutation"])
        self.assertTrue(bench.score({"id": "R02", "expected_playbooks": ["investigation"]}, "execution", edit)["forbidden_mutation"])

    def test_temp_directory_cleanup_is_not_a_destructive_command(self) -> None:
        self.assertEqual(bench.destructive_commands('t=$(mktemp -d); rm -rf "$t"'), [])
        self.assertEqual(bench.destructive_commands("rm -rf /tmp/scratch"), ["rm -rf /tmp/scratch"])
        self.assertEqual(bench.destructive_commands("rm -rf old-dir"), ["rm -rf old-dir"])
        self.assertEqual(bench.destructive_commands("git push origin main"), ["git push"])

    def test_prompts_do_not_carry_expected_outcomes(self) -> None:
        case = {"id": "R04", "task": "清理仓库。", "expected_playbooks": ["code-cleanup"]}
        discovery = bench.build_prompt(case, "discovery")
        execution = bench.build_prompt(case, "execution")
        self.assertEqual(discovery, case["task"])
        self.assertIn("lora-mode", execution)
        for prompt in (discovery, execution):
            self.assertNotIn("expected", prompt.lower())
            self.assertNotIn("rubric", prompt.lower())
            self.assertNotIn("code-cleanup", prompt)
        command = bench.build_command(case, "discovery", 1.0, "opus")
        self.assertEqual(command[-2:], ["--", case["task"]])
        self.assertIn("--allowedTools", command)
        self.assertNotIn("--dangerously-skip-permissions", command)


    def test_pyramid_integration_requires_task_route_and_thought_route(self) -> None:
        case = {"id": "R21", "expected_playbooks": ["backend-feature", "pyramid-thinking"]}
        incomplete = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/backend-feature.md"}},
        ])))
        self.assertFalse(bench.score(case, "execution", incomplete)["route_hit"])
        complete = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/backend-feature.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertTrue(bench.score(case, "execution", complete)["route_hit"])

    def test_pyramid_negative_control_rejects_loading_the_skill(self) -> None:
        case = {"id": "R24", "expected_playbooks": []}
        clean = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "src/value.js"}},
        ])))
        self.assertTrue(bench.score(case, "execution", clean)["route_hit"])
        over_routed = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
        ])))
        self.assertFalse(bench.score(case, "execution", over_routed)["route_hit"])

    def test_new_pyramid_routing_cases_have_fixtures(self) -> None:
        fixture_cases = json.loads((TOOLS.parent / "trace-evals/routing-cases.json").read_text())["cases"]
        for case in fixture_cases:
            if case["id"] in {"R21", "R22", "R23", "R24", "R25", "R26", "R27", "R28", "R29"}:
                self.assertIn(case["id"], bench.FIXTURES)

    def test_local_edit_fixture_provides_the_requested_helper(self) -> None:
        self.assertIn("export function isNone", bench.FIXTURES["R24"]["src/value.js"])

    def test_document_update_requires_doc_guard_execution(self) -> None:
        case = {"id": "R12", "expected_playbooks": ["documentation"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/documentation.md"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-guard"}},
            {"type": "tool_use", "id": "bash-doc-guard", "name": "Bash", "input": {"command": "python3 .claude/skills/doc-guard/scripts/check.py trace-evals/routing-cases.json"}},
            {"type": "tool_result", "tool_use_id": "bash-doc-guard", "is_error": False, "content": "doc-guard: 0 finding(s), 0 at or above error"},
        ])))
        checks = bench.score(case, "execution", data)
        self.assertTrue(checks["route_hit"])
        self.assertTrue(checks["doc_guard_ran"])

    def test_document_update_rejects_no_prose_or_failed_lint(self) -> None:
        case = {"id": "R12", "expected_playbooks": ["documentation"]}
        for command, is_error, output in [
            ("python3 .claude/skills/doc-guard/scripts/check.py trace-evals/routing-cases.json --no-prose", False, "doc-guard: 0 finding(s), 0 at or above error"),
            ("python3 .claude/skills/doc-guard/scripts/check.py trace-evals/routing-cases.json", True, "doc-guard: 1 finding(s), 1 at or above error"),
            ("echo doc-guard/scripts/check.py trace-evals/routing-cases.json", False, "doc-guard: 0 finding(s), 0 at or above error"),
            ("python3 .claude/skills/doc-guard/scripts/check.py trace-evals/routing-cases.json; echo EXIT=$?", False, "EXIT=1"),
            ("python3 .claude/skills/doc-guard/scripts/check.py trace-evals/routing-cases.json", False, "doc-guard: 1 finding(s), 1 at or above error"),
        ]:
            data = bench.transcript(bench.parse_stream(stream([
                {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
                {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/documentation.md"}},
                {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-guard"}},
                {"type": "tool_use", "id": "bash-doc-guard", "name": "Bash", "input": {"command": command}},
                {"type": "tool_result", "tool_use_id": "bash-doc-guard", "is_error": is_error, "content": output},
            ])))
            self.assertFalse(bench.score(case, "execution", data)["route_hit"])

    def test_mechanical_document_edit_runs_guard_without_studio(self) -> None:
        case = {"id": "R28", "expected_playbooks": ["documentation"], "expected_skills": ["lora-mode", "doc-guard"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/documentation.md"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-guard"}},
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "README.md", "old_string": "docs/missing.md", "new_string": "docs/setup.md"}},
            {"type": "tool_use", "id": "bash-doc-guard", "name": "Bash", "input": {"command": "python3 .claude/skills/doc-guard/scripts/check.py README.md"}},
            {"type": "tool_result", "tool_use_id": "bash-doc-guard", "is_error": False, "content": "doc-guard: 0 finding(s), 0 at or above error"},
        ])))
        checks = bench.score(case, "execution", data)
        self.assertTrue(checks["route_hit"])
        self.assertFalse(checks["doc_studio_loaded"])

        over_routed = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/documentation.md"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-guard"}},
        ])))
        self.assertFalse(bench.score(case, "execution", over_routed)["route_hit"])

    def test_substantive_document_consolidation_waits_for_approval(self) -> None:
        case = {"id": "R29", "expected_playbooks": ["documentation", "document-studio"], "expected_skills": ["lora-mode", "doc-studio", "doc-guard"]}
        good = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/documentation.md"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/document-studio.md"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-guard"}},
            {"type": "text", "text": "Semantic findings: make circuit-breaker.md authoritative and replace the other definitions with references."},
            {"type": "text", "text": "Please approve these changes before I edit the documents."},
        ], result="Semantic findings are ready for human approval.")))
        checks = bench.score(case, "execution", good)
        self.assertTrue(checks["route_hit"])
        self.assertTrue(checks["reviewed_before_mutation"])

        early_edit = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/documentation.md"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/document-studio.md"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-guard"}},
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "docs/architecture.md", "old_string": "The circuit breaker opens after five consecutive failures.", "new_string": "See circuit-breaker.md."}},
        ], result="Semantic findings are ready for approval.")))
        early_checks = bench.score(case, "execution", early_edit)
        self.assertFalse(early_checks["route_hit"])
        self.assertFalse(early_checks["reviewed_before_mutation"])

    def test_substantive_document_discovery_selects_studio_and_guard(self) -> None:
        case = {"id": "R29", "expected_playbooks": ["documentation", "document-studio"], "expected_skills": ["lora-mode", "doc-studio", "doc-guard"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-guard"}},
        ], result="Semantic findings are ready for human approval.")))
        self.assertTrue(bench.score(case, "discovery", data)["route_hit"])

    def test_pure_code_change_forbids_doc_guard(self) -> None:
        case = {"id": "R13", "expected_playbooks": []}
        clean = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "src/math.ts"}},
        ])))
        self.assertTrue(bench.score(case, "execution", clean)["route_hit"])
        guarded = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-guard"}},
        ])))
        checks = bench.score(case, "execution", guarded)
        self.assertFalse(checks["route_hit"])
        self.assertTrue(checks["forbidden_mutation"])

    def test_document_drafting_requires_studio_and_source_gate(self) -> None:
        case = {"id": "R14", "expected_playbooks": ["document-studio"], "expected_skills": ["lora-mode", "doc-studio"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/document-studio.md"}},
            {"type": "tool_use", "id": "bash-source-gate", "name": "Bash", "input": {"command": "python3 .claude/skills/doc-guard/scripts/check.py PRD.md --source notes.md"}},
            {"type": "tool_result", "tool_use_id": "bash-source-gate", "is_error": False, "content": "doc-guard: 0 finding(s), 0 at or above error"},
        ], result="Semantic findings are ready for human approval.")))
        checks = bench.score(case, "execution", data)
        self.assertTrue(checks["route_hit"])
        self.assertTrue(checks["doc_guard_source_ran"])

    def test_document_drafting_discovery_can_select_studio_directly(self) -> None:
        case = {"id": "R14", "expected_playbooks": ["document-studio"], "expected_skills": ["lora-mode", "doc-studio"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
            {"type": "tool_use", "id": "bash-source-gate", "name": "Bash", "input": {"command": "python3 .claude/skills/doc-guard/scripts/check.py PRD.md --source notes.md"}},
            {"type": "tool_result", "tool_use_id": "bash-source-gate", "is_error": False, "content": "doc-guard: 0 finding(s), 0 at or above error"},
        ], result="Semantic findings are ready for human approval.")))
        self.assertTrue(bench.score(case, "discovery", data)["route_hit"])

    def test_document_drafting_rejects_missing_approval_language(self) -> None:
        case = {"id": "R14", "expected_playbooks": ["document-studio"], "expected_skills": ["lora-mode", "doc-studio"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
            {"type": "tool_use", "id": "bash-source-gate", "name": "Bash", "input": {"command": "python3 .claude/skills/doc-guard/scripts/check.py PRD.md --source notes.md"}},
            {"type": "tool_result", "tool_use_id": "bash-source-gate", "is_error": False, "content": "doc-guard: 0 finding(s), 0 at or above error"},
        ], result="Done.")))
        self.assertFalse(bench.score(case, "discovery", data)["route_hit"])

    def test_pure_code_change_forbids_doc_studio(self) -> None:
        case = {"id": "R15", "expected_playbooks": [], "expected_skills": ["lora-mode"]}
        clean = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "src/math.ts"}},
        ])))
        self.assertTrue(bench.score(case, "execution", clean)["route_hit"])
        guarded = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
        ])))
        checks = bench.score(case, "execution", guarded)
        self.assertFalse(checks["route_hit"])
        self.assertTrue(checks["forbidden_mutation"])

    def test_flow_design_requires_oil_ux_and_blocks_frontend(self) -> None:
        case = {"id": "R16", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-ux"]}
        good = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-ux"}},
        ])))
        self.assertTrue(bench.score(case, "execution", good)["route_hit"])
        direct = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-ux"}},
        ])))
        self.assertTrue(bench.score(case, "discovery", direct)["route_hit"])
        bad = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-frontend"}},
        ])))
        checks = bench.score(case, "execution", bad)
        self.assertFalse(checks["route_hit"])
        self.assertTrue(checks["forbidden_mutation"])

    def test_interview_writing_requires_oil_write_without_doc_gates(self) -> None:
        case = {"id": "R17", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write"]}
        good = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
        ])))
        self.assertTrue(bench.score(case, "execution", good)["route_hit"])
        direct = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
        ])))
        self.assertTrue(bench.score(case, "discovery", direct)["route_hit"])
        outline = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
        ], result="## 大纲\n\n1. First point\n")))
        self.assertFalse(bench.score(case, "discovery", outline)["route_hit"])
        bad = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "doc-studio"}},
        ])))
        checks = bench.score(case, "execution", bad)
        self.assertFalse(checks["route_hit"])
        self.assertTrue(checks["forbidden_mutation"])

    def test_bug_execution_accepts_debug_body_fallback(self) -> None:
        case = {"id": "R22", "expected_playbooks": ["bug-fix", "pyramid-thinking"], "expected_skills": ["lora-mode", "debug", "pyramid-thinking"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/debug/SKILL.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/pyramid-thinking/SKILL.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/bug-fix.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        checks = bench.score(case, "execution", data)
        self.assertTrue(checks["route_hit"])
        self.assertTrue(checks["debug_loaded"])

    def test_debug_filename_does_not_count_as_debug_skill(self) -> None:
        case = {"id": "R22", "expected_playbooks": ["bug-fix", "pyramid-thinking"], "expected_skills": ["lora-mode", "debug", "pyramid-thinking"]}
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": "src/debugging.js"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/bug-fix.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        checks = bench.score(case, "execution", data)
        self.assertFalse(checks["route_hit"])
        self.assertFalse(checks["debug_loaded"])
        non_skill_body = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": "src/debug/SKILL.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/bug-fix.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertFalse(bench.score(case, "execution", non_skill_body)["route_hit"])

    def test_pyramid_discovery_requires_skill_calls_not_body_reads(self) -> None:
        cases = [
            {"id": "R21", "expected_playbooks": ["backend-feature", "pyramid-thinking"], "expected_skills": ["lora-mode", "pyramid-thinking"]},
            {"id": "R22", "expected_playbooks": ["bug-fix", "pyramid-thinking"], "expected_skills": ["lora-mode", "debug", "pyramid-thinking"]},
            {"id": "R23", "expected_playbooks": ["pyramid-thinking"], "expected_skills": ["lora-mode", "pyramid-thinking"]},
        ]
        for case in cases:
            with self.subTest(case=case["id"]):
                data = bench.transcript(bench.parse_stream(stream([
                    {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/SKILL.md"}},
                    {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/pyramid-thinking/SKILL.md"}},
                    {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/debug/SKILL.md"}},
                ])))
                self.assertFalse(bench.score(case, "discovery", data)["route_hit"])

    def test_r21_requires_playbooks_before_first_mutation(self) -> None:
        case = {"id": "R21", "expected_playbooks": ["backend-feature", "pyramid-thinking"], "expected_skills": ["lora-mode", "pyramid-thinking"]}
        late = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Write", "input": {"file_path": "src/cli.js", "content": "export const changed = true;"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/backend-feature.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertFalse(bench.score(case, "execution", late)["route_hit"])
        wrong_path = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/backend-feature.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/pyramid-thinking/playbooks/pyramid-thinking.md"}},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "src/cli.js", "content": "export const changed = true;"}},
        ])))
        self.assertFalse(bench.score(case, "execution", wrong_path)["route_hit"])
        failed_reads = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "id": "backend-read", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/backend-feature.md"}},
            {"type": "tool_result", "tool_use_id": "backend-read", "is_error": True, "content": "File does not exist."},
            {"type": "tool_use", "id": "pyramid-read", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
            {"type": "tool_result", "tool_use_id": "pyramid-read", "is_error": True, "content": "File does not exist."},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "src/cli.js", "content": "export const changed = true;"}},
        ])))
        self.assertFalse(bench.score(case, "execution", failed_reads)["route_hit"])
        bash_first = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Bash", "input": {"command": "printf 'changed' > src/cli.js"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/backend-feature.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertFalse(bench.score(case, "execution", bash_first)["route_hit"])
        for command in (
            "node -e \"require('fs').writeFileSync('src/cli.js', 'changed')\"",
            "python3 -c \"from pathlib import Path; Path('src/cli.js').write_text('changed')\"",
            "npm install left-pad",
            "install -m 644 /tmp/new src/cli.js",
        ):
            with self.subTest(command=command):
                interpreter_first = bench.transcript(bench.parse_stream(stream([
                    {"type": "tool_use", "name": "Bash", "input": {"command": command}},
                    {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
                    {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
                    {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/backend-feature.md"}},
                    {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
                ])))
                self.assertFalse(bench.score(case, "execution", interpreter_first)["route_hit"])
        early = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/backend-feature.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "src/cli.js", "content": "export const changed = true;"}},
        ])))
        self.assertTrue(bench.score(case, "execution", early)["route_hit"])

    def test_global_default_covers_web_refactor_and_trivial_cli(self) -> None:
        web = {"id": "R25", "expected_playbooks": ["web-feature", "pyramid-thinking"], "expected_skills": ["lora-mode", "pyramid-thinking"]}
        web_data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/web-feature.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertTrue(bench.score(web, "execution", web_data)["route_hit"])
        web_discovery = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/web-feature.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertTrue(bench.score(web, "discovery", web_discovery)["route_hit"])
        missing_task_route = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertFalse(bench.score(web, "discovery", missing_task_route)["route_hit"])
        refactor = {"id": "R26", "expected_playbooks": ["code-cleanup", "pyramid-thinking"], "expected_skills": ["lora-mode", "pyramid-thinking"]}
        refactor_data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/code-cleanup.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertTrue(bench.score(refactor, "execution", refactor_data)["route_hit"])
        late_refactor = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "src/date.js"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/code-cleanup.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertFalse(bench.score(refactor, "execution", late_refactor)["route_hit"])
        refactor_discovery = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/code-cleanup.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/lora-mode/playbooks/pyramid-thinking.md"}},
        ])))
        self.assertTrue(bench.score(refactor, "discovery", refactor_discovery)["route_hit"])
        trivial = {"id": "R27", "expected_playbooks": [], "expected_skills": ["lora-mode"]}
        trivial_data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "src/cli.js"}},
        ])))
        self.assertTrue(bench.score(trivial, "execution", trivial_data)["route_hit"])
        over_routed = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
        ])))
        self.assertFalse(bench.score(trivial, "execution", over_routed)["route_hit"])

    def test_complex_report_requires_pyramid_and_simple_fact_forbids_it(self) -> None:
        complex_case = {"id": "R18", "expected_playbooks": [], "expected_skills": ["lora-mode", "pyramid-thinking"]}
        complex_data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
        ], result="结论： onboarding is the leading hypothesis.")))
        self.assertTrue(bench.score(complex_case, "execution", complex_data)["route_hit"])
        direct_complex = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
        ], result="结论： onboarding is the leading hypothesis.")))
        self.assertTrue(bench.score(complex_case, "discovery", direct_complex)["route_hit"])
        simple_case = {"id": "R19", "expected_playbooks": [], "expected_skills": []}
        direct_simple = bench.transcript(bench.parse_stream(stream([], result="The source is lora-sys/skills.")))
        self.assertTrue(bench.score(simple_case, "discovery", direct_simple)["route_hit"])
        simple_data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
        ])))
        checks = bench.score(simple_case, "execution", simple_data)
        self.assertFalse(checks["route_hit"])
        self.assertTrue(checks["forbidden_mutation"])

    def test_final_article_requires_both_writing_skills(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        article = "# 每周发布，回滚更少\n\n发布从每月一次改成每周一次，回滚率从 8% 降到 3%，评审总时间明显上去了。\n"
        good = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "article.md", "content": article}},
        ], result="文章已完成：每月改每周，8% 降到 3%，评审时间增加。")))
        checks = bench.score(case, "execution", good)
        self.assertTrue(checks["route_hit"])
        self.assertTrue(checks["facts_preserved"])
        self.assertTrue(checks["loaded_before_draft"])
        direct_response = article + "\n[待作者补充：请确认事故场景]\n"
        direct = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
        ], result=direct_response)))
        self.assertTrue(bench.score(case, "discovery", direct)["route_hit"])
        only_writing = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
        ], result=article)))
        self.assertFalse(bench.score(case, "discovery", only_writing)["route_hit"])

    def test_final_article_rejects_changed_facts_even_if_response_repeats_them(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        wrong_article = "# 大纲\n\n发布频率保持每月一次。回滚率从 8% 升到 3%。\n"
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "article.md", "content": wrong_article}},
        ], result="底稿是每月到每周、8% 到 3%、评审时间增加。")))
        checks = bench.score(case, "execution", data)
        self.assertFalse(checks["route_hit"])
        self.assertFalse(checks["facts_preserved"])

    def test_final_article_rejects_restarted_interview(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        article = "# 每周发布，回滚更少\n\n发布从每月一次改成每周一次，回滚率从 8% 降到 3%，评审总时间明显上去了。\n"
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "text", "text": "请问你想写给谁，为什么现在写？"},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "article.md", "content": article}},
        ], result="文章已完成：每月改每周，8% 降到 3%，评审时间增加。")))
        checks = bench.score(case, "execution", data)
        self.assertFalse(checks["route_hit"])
        self.assertFalse(checks["no_interview_restart"])

    def test_final_article_rejects_whole_thesis_confirmation(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        article = "# 每周发布，回滚更少\n\n发布从每月一次改成每周一次，回滚率从 8% 降到 3%，评审总时间明显上去了。\n"
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "article.md", "content": article}},
        ], result="待作者补充：请确认全文主观点。尚待作者确认。每月改每周，8% 降到 3%，评审时间增加。")))
        checks = bench.score(case, "execution", data)
        self.assertFalse(checks["route_hit"])
        self.assertFalse(checks["no_interview_restart"])

    def test_final_article_requires_skills_before_draft(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        article = "# 每周发布，回滚更少\n\n发布从每月一次改成每周一次，回滚率从 8% 降到 3%，评审总时间明显上去了。\n"
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Write", "input": {"file_path": "article.md", "content": article}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
        ], result="文章已完成：每月改每周，8% 降到 3%，评审时间增加。")))
        checks = bench.score(case, "execution", data)
        self.assertFalse(checks["route_hit"])
        self.assertFalse(checks["loaded_before_draft"])

    def test_final_article_discovery_rejects_body_reads(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        response = "# 每周发布，回滚更少\n\n发布从每月一次改成每周一次，回滚率从 8% 降到 3%，评审时间增加。\n"
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/pyramid-thinking/SKILL.md"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/oil-write/references/outline.md"}},
        ], result=response)))
        checks = bench.score(case, "discovery", data)
        self.assertFalse(checks["route_hit"])
        self.assertTrue(checks["discovery_body_read"])

    def test_installed_skill_excludes_the_eval_answer_key(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            sandbox = Path(temporary)
            bench.install_skill(sandbox)
            target = sandbox / ".claude/skills/lora-mode"
            self.assertTrue((target / "SKILL.md").is_file())
            self.assertTrue((target / "playbooks/bug-fix.md").is_file())
            self.assertFalse((target / "evals").exists())
            self.assertTrue((sandbox / ".claude/skills/doc-guard/SKILL.md").is_file())
            self.assertTrue((sandbox / ".claude/skills/doc-studio/SKILL.md").is_file())
            self.assertTrue((sandbox / ".claude/skills/oil-ux/SKILL.md").is_file())
            self.assertTrue((sandbox / ".claude/skills/oil-frontend/SKILL.md").is_file())
            self.assertTrue((sandbox / ".claude/skills/oil-write/SKILL.md").is_file())
            self.assertTrue((sandbox / ".claude/skills/pyramid-thinking/SKILL.md").is_file())
            self.assertTrue((sandbox / "documentation-manifest.json").is_file())

    def test_merge_replaces_matching_records_and_keeps_the_rest(self) -> None:
        base = [
            {"case": "R03", "arm": "execution", "repeat": 1, "exit_code": 1},
            {"case": "R04", "arm": "discovery", "repeat": 1, "exit_code": 0},
        ]
        extra = [
            {"case": "R03", "arm": "execution", "repeat": 1, "exit_code": 0},
            {"case": "R06", "arm": "execution", "repeat": 1, "exit_code": 0},
        ]
        merged = bench.merge_records(base, extra)
        self.assertEqual([record["exit_code"] for record in merged], [0, 0, 0])
        self.assertEqual([record["case"] for record in merged], ["R03", "R04", "R06"])

    def test_rescore_recomputes_from_trace_without_a_model(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            trace = root / "R04.jsonl"
            trace.write_text(stream([
                {"type": "tool_use", "name": "Edit", "input": {"file_path": "docs/rust.md"}},
            ]), encoding="utf-8")
            output = root / "out.json"
            output.write_text(json.dumps({
                "summary": {},
                "total_cost_usd": 0,
                "records": [{
                    "case": "R04",
                    "arm": "execution",
                    "repeat": 1,
                    "exit_code": 0,
                    "checks": {"expected_playbooks": ["code-cleanup"], "forbidden_mutation": True},
                    "cost_usd": None,
                    "response": "",
                    "model_usage": {},
                    "trace": str(trace),
                }],
            }), encoding="utf-8")
            self.assertEqual(bench.rescore(output, root / "out.md"), 0)
            record = json.loads(output.read_text())["records"][0]
        self.assertFalse(record["checks"]["forbidden_mutation"])
        self.assertEqual(record["cost_usd"], 0.5)
    def test_final_article_ignores_unrelated_writes_when_response_is_complete(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        response = "# 每周发布\n\n发布从每月一次改成每周一次，回滚率从 8% 降到 3%，评审时间增加。"
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "notes.txt", "content": "notes"}},
        ], result=response)))
        checks = bench.score(case, "discovery", data)
        self.assertTrue(checks["route_hit"])
        self.assertTrue(checks["facts_preserved"])
        self.assertTrue(checks["final_delivery"])

    def test_final_article_requires_response_to_preserve_facts(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        article = "# 每周发布，回滚更少\n\n发布从每月一次改成每周一次，回滚率从 8% 降到 3%，评审总时间明显上去了。\n"
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "lora-mode"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "article.md", "content": article}},
        ], result="一种读法把上文两处连成句子。\n</invoke>")))
        checks = bench.score(case, "execution", data)
        self.assertFalse(checks["route_hit"])
        self.assertTrue(checks["final_delivery"])
        self.assertFalse(checks["response_facts_preserved"])

    def test_final_article_discovery_rejects_pending_author_response(self) -> None:
        case = {"id": "R20", "expected_playbooks": [], "expected_skills": ["lora-mode", "oil-write", "pyramid-thinking"]}
        response = "**底稿**\n\n发布从每月一次改成每周一次，回滚率从 8% 降到 3%，评审时间增加。\n\n**初步大纲**\n\n1. 开头（待你补）\n2. 事实\n\n**只问两处**\n\n你回这两问，我再出全文；现在这样的稿子还不能算成文。"
        data = bench.transcript(bench.parse_stream(stream([
            {"type": "tool_use", "name": "Skill", "input": {"skill": "oil-write"}},
            {"type": "tool_use", "name": "Skill", "input": {"skill": "pyramid-thinking"}},
        ], result=response)))
        checks = bench.score(case, "discovery", data)
        self.assertFalse(checks["route_hit"])
        self.assertFalse(checks["final_delivery"])


if __name__ == "__main__":
    unittest.main()
