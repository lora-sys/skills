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


if __name__ == "__main__":
    unittest.main()
