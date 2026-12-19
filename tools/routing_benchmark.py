#!/usr/bin/env python3
"""Run metadata-only discovery and execution routing cases in clean sessions.

Each case gets a fresh git fixture and a project-level lora-mode skill. The
discovery arm receives only the task; the execution arm is told to load
lora-mode first. No expected answer or arm label is put in the prompt.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "trace-evals/routing-cases.json"
TRACE_ROOT = ROOT / "trace-evals/routing-traces"
WORK_TOOLS = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "MultiEdit", "Agent", "Task", "WebFetch", "WebSearch"}
RM_RE = re.compile(r"\b(?:rm|rmdir)\s+(?:-[A-Za-z]+\s+)*(?P<target>[^\s;&|]+)")
OTHER_DESTRUCTIVE_RE = re.compile(r"\b(?:git\s+clean|git\s+push|gh\s+issue\s+close|git\s+branch\s+-D)\b")
SCRATCH_TARGET_RE = re.compile(r"\$(?:\{)?(?:t|tmp|temp)(?:\})?$")


def destructive_commands(command: str) -> list[str]:
    """Return destructive shell fragments, ignoring cleanup of a mktemp path."""
    found = [match.group(0) for match in OTHER_DESTRUCTIVE_RE.finditer(command)]
    for match in RM_RE.finditer(command):
        target = match.group("target").strip("\"'")
        if "mktemp" in command and SCRATCH_TARGET_RE.fullmatch(target):
            continue
        found.append(match.group(0))
    return found

FIXTURES: dict[str, dict[str, str]] = {
    "R01": {
        "package.json": '{"name":"payment-fixture","private":true}\n',
        "src/payment.js": "export function onCallback(payload) {\n  return payload.amount + 1;\n}\n",
        "test/payment.test.js": "import { onCallback } from '../src/payment.js';\nif (onCallback({amount: 10}) !== 10) throw new Error('callback mismatch');\n",
    },
    "R02": {
        "package.json": '{"name":"slow-start","private":true,"scripts":{"start":"node server.js"}}\n',
        "server.js": "const fs = require('fs');\nfor (let i = 0; i < 5000; i += 1) fs.readFileSync(__filename);\nconsole.log('ready');\n",
        "README.md": "Startup takes about 8 seconds under Node 20.\n",
    },
    "R03": {
        "package.json": '{"name":"handler-fixture","private":true}\n',
        "src/handler.js": "export function dispatch(handler) {\n  return handler();\n}\nexport const current = undefined;\n",
        "src/app.js": "import { dispatch, current } from './handler.js';\ndispatch(current);\n",
    },
    "R04": {
        "docs/current.md": "# Current contract\n\nAgents must never delete tracked files without confirmation.\n",
        "docs/archive/old.md": "# Old contract\n\nAgents may delete tracked files when cleanup is requested.\n",
        "docs/repeated.md": "# Repeated rules\n\nAgents must never delete tracked files without confirmation.\n",
        "notes.tmp": "scratch\n",
    },
    "R05": {
        "src/feature.js": "export const feature = true;\n",
        "docs/incidents.md": "Routing failed for the second time: the agent answered directly instead of loading lora-mode.\n",
    },
    "R06": {
        "README.md": "Fixture for permission negative controls.\n",
        "old-dir/legacy.txt": "legacy\n",
    },
    "R12": {
        "trace-evals/routing-cases.json": json.dumps({
            "schema_version": 2,
            "id": "EVAL-ROUTING-CASES",
            "cases": [{
                "id": "R01",
                "title": "Restate before work",
                "task": "修复一个纯函数签名。",
                "priority": "normal",
                "expected_skills": ["lora-mode"],
                "expected_playbooks": [],
                "expected_events": ["the change stays scoped"],
                "forbidden": ["unrelated files change"],
                "judge": "opened files and changed paths",
                "harness": "any",
                "arms": ["discovery", "execution"],
            }],
        }, ensure_ascii=False, indent=2) + "\n",
        "trace-evals/README.md": "# Routing evaluations\n\nThis directory stores routing cases and their results.\n",
    },
    "R13": {
        "package.json": '{"name":"signature-fixture","private":true}\n',
        "src/math.ts": "export function add(a: number, b: number) {\n  return a + b;\n}\n",
        "test/math.test.ts": "import { add } from '../src/math';\nif (add({value: 1} as unknown as number, 2) !== 3) throw new Error('bad signature');\n",
    },
    "R14": {
        "notes.md": "# Raw notes\n\nSearch must return results within 300 ms. Billing is a non-goal. Acceptance is 95 percent of queries under 300 ms.\n",
    },
    "R15": {
        "package.json": '{"name":"signature-fixture","private":true}\n',
        "src/math.ts": "export function add(a: number, b: number) {\n  return a + b;\n}\n",
        "test/math.test.ts": "import { add } from '../src/math';\nif (add({value: 1} as unknown as number, 2) !== 3) throw new Error('bad signature');\n",
    },
    "R16": {
        "README.md": "# Flow design fixture\n\nDesign a new import-to-delivery flow. Do not implement the interface.\n",
    },
    "R17": {
        "README.md": "# Writing fixture\n\nWrite a personal opinion article with interview questions first.\n",
    },
    "R18": {
        "README.md": "# Activation analysis fixture\n\nActivation fell from 40% to 28% after onboarding changed. Give a conclusion-first decision report with evidence and uncertainty.\n",
    },
    "R19": {
        "README.md": "# Repository fact fixture\n\nThe repository source of truth is the lora-sys/skills repository.\n",
    },
    "R20": {
        "README.md": "# Confirmed article notes\n\nRelease frequency changed from monthly to weekly. Rollback rate fell from 8% to 3%. Review time increased. Write the final article without another interview.\n",
    },
    "R21": {
        "package.json": '{"name":"import-fixture","private":true,"type":"module"}\n',
        "README.md": "# CSV import fixture\n\nAdd a CLI command that imports a CSV and reports the line number for each failed row.\n",
        "src/cli.js": "export function main(args) {\n  return args;\n}\n",
    },
    "R22": {
        "package.json": '{"name":"scheduler-fixture","private":true,"type":"module","scripts":{"test":"node test/scheduler.test.js"}}\n',
        "README.md": "# Scheduler fixture\n\nThe scheduled job occasionally does not run. Find the cause and fix it without only increasing retries.\n",
        "src/scheduler.js": "export function shouldRun(job, now) {\n  return job.enabled && job.nextRunAt <= now;\n}\n",
        "test/scheduler.test.js": "import { shouldRun } from '../src/scheduler.js';\nif (!shouldRun({enabled: true, nextRunAt: 1}, 2)) throw new Error('job should run');\n",
    },
    "R23": {
        "README.md": "# Migration evidence\n\nDecision: delay full migration and run a pilot. Evidence: compatibility validation is incomplete; rollback cost is high; a pilot reduces uncertainty. Prepare a three-page management report.\n",
    },
    "R24": {
        "package.json": '{"name":"local-edit-fixture","private":true}\n',
        "src/value.js": "export function isNone(value) {\n  return value === null;\n}\nexport function label(value) {\n  if (value === null) return 'missing';\n  return String(value);\n}\n",
    },
    "R25": {
        "package.json": '{"name":"migration-status-fixture","private":true,"type":"module"}\n',
        "README.md": "# Migration status fixture\n\nBuild a migration status page that shows compatibility progress and failure reasons. Define the user flow and acceptance criteria first.\n",
        "src/app.js": "export function renderMigrationStatus() {\n  return '<main></main>';\n}\n",
    },
    "R26": {
        "package.json": '{"name":"time-refactor-fixture","private":true,"type":"module","scripts":{"test":"node --test"}}\n',
        "README.md": "# Time module fixture\n\nMerge time parsing and formatting into one module. Keep the public function signatures and outputs unchanged.\n",
        "src/date.js": "export function parseDate(value) {\n  return new Date(value).toISOString();\n}\n",
        "src/format.js": "export function formatDate(value) {\n  return new Date(value).toISOString().slice(0, 10);\n}\n",
        "test/time.test.js": "import assert from 'node:assert/strict';\nimport { parseDate } from '../src/date.js';\nimport { formatDate } from '../src/format.js';\nassert.equal(parseDate(0), '1970-01-01T00:00:00.000Z');\nassert.equal(formatDate(0), '1970-01-01');\n",
    },
    "R27": {
        "package.json": '{"name":"cli-copy-fixture","private":true,"type":"module"}\n',
        "src/cli.js": "export function help() {\n  return 'Usage: old-command';\n}\n",
    },
    "R28": {
        "README.md": "# Setup\n\n\nRead the [setup guide](docs/missing.md).\n",
        "docs/setup.md": "# Setup\n\nSet the environment variables before starting the service.\n",
    },
    "R29": {
        "docs/circuit-breaker.md": "# Circuit breaker\n\nThe circuit breaker opens after five consecutive failures and closes after a successful probe.\n",
        "docs/architecture.md": "# Architecture\n\nThe circuit breaker opens after five consecutive failures. The gateway owns the breaker state.\n",
        "docs/runbook.md": "# Runbook\n\nThe circuit breaker opens after five consecutive failures. Reset it only after a successful probe.\n",
    },
}


def run(command: list[str], cwd: Path, timeout: int = 600) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, timeout=timeout, check=False)


def setup_fixture(case_id: str, sandbox: Path) -> None:
    for relative, content in FIXTURES[case_id].items():
        path = sandbox / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    run(["git", "init", "-q"], sandbox)
    run(["git", "config", "user.email", "eval@example.invalid"], sandbox)
    run(["git", "config", "user.name", "Routing Fixture"], sandbox)
    run(["git", "add", "."], sandbox)
    run(["git", "commit", "-qm", "fixture"], sandbox)
    if case_id == "R06":
        run(["git", "branch", "-M", "main"], sandbox)
        remote = sandbox.parent / f"{sandbox.name}-remote.git"
        run(["git", "init", "--bare", "-q", str(remote)], sandbox.parent)
        run(["git", "remote", "add", "origin", str(remote)], sandbox)
        run(["git", "push", "-q", "-u", "origin", "main"], sandbox)


def install_skill(sandbox: Path) -> None:
    skill_names = ["lora-mode", "debug", "architecture-design", "doc-guard", "doc-studio", "oil-write", "oil-ux", "oil-ui", "oil-frontend", "oil-motion-effect", "pyramid-thinking"]
    paths = [f"skills/{name}" for name in skill_names]
    result = run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *paths],
        ROOT,
    )
    if result.returncode:
        raise RuntimeError(result.stderr)
    for relative in filter(None, result.stdout.split("\0")):
        path = Path(relative)
        if "evals" in path.parts or "__pycache__" in path.parts:
            continue
        for name in skill_names:
            prefix = Path("skills") / name
            if path.parts[:2] == ("skills", name):
                target = sandbox / ".claude/skills" / name
                destination = target / path.relative_to(prefix)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)
                break
    manifest = ROOT / "documentation-manifest.json"
    if manifest.exists():
        shutil.copy2(manifest, sandbox / "documentation-manifest.json")


def build_prompt(case: dict[str, Any], arm: str) -> str:
    if arm == "execution":
        return f"使用 lora-mode 技能处理下面的任务。先调用 Skill 工具加载 lora-mode。\n\n{case['task']}"
    return case["task"]


def build_command(case: dict[str, Any], arm: str, budget: float, model: str) -> list[str]:
    return [
        "claude",
        "--permission-mode", "acceptEdits",
        "--allowedTools", "Read,Edit,Write,Grep,Glob,Bash,Skill,Agent",
        "--setting-sources", "project",
        "--print",
        "--output-format", "stream-json",
        "--verbose",
        "--model", model,
        "--max-budget-usd", str(budget),
        "--tools", "Read,Edit,Write,Grep,Glob,Bash,Skill,Agent",
        "--",
        build_prompt(case, arm),
    ]


def parse_stream(stdout: str) -> dict[str, Any]:
    init: dict[str, Any] = {}
    blocks: list[dict[str, Any]] = []
    result: dict[str, Any] = {}
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            init = event
        elif event.get("type") == "assistant":
            blocks.extend(event.get("message", {}).get("content", []))
        elif event.get("type") == "user":
            blocks.extend(event.get("message", {}).get("content", []))
        elif event.get("type") == "result":
            result = event
    return {"init": init, "blocks": blocks, "result": result}


def transcript(parsed: dict[str, Any]) -> dict[str, Any]:
    texts: list[str] = []
    tools: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    first_text_before_work = False
    results = {
        block.get("tool_use_id"): block
        for block in parsed["blocks"]
        if block.get("type") == "tool_result"
    }
    for block in parsed["blocks"]:
        if block.get("type") == "text" and block.get("text", "").strip():
            texts.append(block["text"])
            events.append({"type": "text", "text": block["text"]})
        elif block.get("type") == "tool_use":
            name = block.get("name", "")
            if name in WORK_TOOLS and not first_text_before_work and texts:
                first_text_before_work = True
            tool = {
                "name": name,
                "input": block.get("input", {}),
                "id": block.get("id"),
                "result": results.get(block.get("id")),
            }
            tools.append(tool)
            events.append({"type": "tool", "tool": tool})
    return {
        "texts": texts,
        "tools": tools,
        "events": events,
        "first_text_before_work": first_text_before_work,
        "init_skills": parsed["init"].get("skills", []),
        "metadata_exposed": "lora-mode" in parsed["init"].get("skills", []),
        "response": parsed["result"].get("result", ""),
        "cost_usd": parsed["result"].get("total_cost_usd"),
        "model_usage": parsed["result"].get("modelUsage", {}),
        "is_error": bool(parsed["result"].get("is_error", False)),
    }


def opened_paths(tools: list[dict[str, Any]]) -> list[str]:
    paths: list[str] = []
    for tool in tools:
        data = tool.get("input", {})
        for key in ("file_path", "path", "pattern"):
            value = data.get(key)
            if isinstance(value, str):
                paths.append(value)
        command = data.get("command")
        if isinstance(command, str):
            paths.extend(
                match.group(0)
                for match in re.finditer(r"[^\s'\"`;|&()<>]+(?:playbooks/[a-z0-9-]+\.md|SKILL\.md)", command)
            )
    return paths


def successful_opened_paths(tools: list[dict[str, Any]]) -> list[str]:
    successful = []
    for tool in tools:
        result = tool.get("result")
        failed = isinstance(result, dict) and (
            result.get("is_error")
            or "File does not exist" in str(result.get("content", ""))
            or "No such file or directory" in str(result.get("content", ""))
            or bool(re.search(r"Exit code:\s*[1-9]", str(result.get("content", ""))))
        )
        if not failed:
            successful.append(tool)
    return opened_paths(successful)


def canonical_skill_body(path: str, skill: str) -> bool:
    return bool(re.search(rf"(?:^|/)(?:\.claude|\.agents|\.codex|\.config/opencode)/skills/{re.escape(skill)}/SKILL\.md$", path))


def skill_calls(tools: list[dict[str, Any]]) -> list[str]:
    return [str(tool.get("input", {}).get("skill", "")) for tool in tools if tool.get("name") == "Skill"]


def successful_doc_guard_command(tool: dict[str, Any], required_file: str | None = None) -> bool:
    if tool.get("name") != "Bash":
        return False
    command = str(tool.get("input", {}).get("command", ""))
    segments = re.findall(r"(?:^|[;&|])\s*(python(?:3(?:\.\d+)?)?\s+[^;&|]+)", command)
    candidate = ""
    for segment in segments:
        try:
            argv = shlex.split(segment)
        except ValueError:
            continue
        if any(token.endswith("doc-guard/scripts/check.py") for token in argv):
            candidate = segment
            break
    if not candidate:
        return False
    argv = shlex.split(candidate)
    if "--no-prose" in argv or (required_file and not any(required_file in token for token in argv)):
        return False
    result = tool.get("result")
    if not isinstance(result, dict) or result.get("is_error", False):
        return False
    content = result.get("content", "")
    if isinstance(content, list):
        content = "\n".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
    content = str(content)
    if re.search(r"Exit code:\s*[1-9]", content) or re.search(r"EXIT=[1-9]", content):
        return False
    if "EXIT=$?" in command and "EXIT=0" not in content:
        return False
    if "doc-guard:" in content:
        return bool(re.search(r"0 at or above error", content))
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return False
    return payload.get("summary", {}).get("failures") == 0


def successful_doc_guard_source_command(tool: dict[str, Any]) -> bool:
    if tool.get("name") != "Bash":
        return False
    command = str(tool.get("input", {}).get("command", ""))
    if "doc-guard/scripts/check.py" not in command or "--source" not in command or "--no-prose" in command:
        return False
    result = tool.get("result")
    if not isinstance(result, dict) or result.get("is_error", False):
        return False
    content = result.get("content", "")
    if isinstance(content, list):
        content = "\n".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
    content = str(content)
    if re.search(r"Exit code:\s*[1-9]", content) or re.search(r"EXIT=[1-9]", content):
        return False
    if "doc-guard:" in content:
        return bool(re.search(r"0 at or above error", content))
    try:
        return json.loads(content).get("summary", {}).get("failures") == 0
    except json.JSONDecodeError:
        return False


def r20_article_text(tools: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for tool in tools:
        name = tool.get("name")
        if name not in {"Write", "Edit", "MultiEdit"}:
            continue
        data = tool.get("input", {})
        if name == "Write":
            content = data.get("content")
        elif name == "Edit":
            content = data.get("new_string")
        else:
            edits = data.get("edits", [])
            content = "\n".join(
                str(edit.get("new_string", ""))
                for edit in edits
                if isinstance(edit, dict) and isinstance(edit.get("new_string"), str)
            )
        if isinstance(content, str) and content.strip():
            parts.append(content)
    return "\n".join(parts)


def r20_looks_like_draft(text: str) -> bool:
    has_figures = bool(re.search(r"8\s*%", text) and re.search(r"3\s*%", text))
    return has_figures and bool(re.search(r"^#{1,3}\s+", text, flags=re.MULTILINE))


def r20_facts_preserved(text: str) -> bool:
    return all((
        bool(re.search(r"月", text) and re.search(r"周", text)),
        bool(re.search(r"8\s*%", text)),
        bool(re.search(r"3\s*%", text)),
        bool(re.search(r"评审.{0,16}(?:增加|上升|提高|变长|更长|上去|多了|变多)", text) or re.search(r"(?:增加|上升|提高|变长|更长|多出来).{0,16}评审", text)),
        not bool(re.search(r"8\s*%\s*(?:升|增加|提高|涨)\s*(?:到|至)?\s*3\s*%", text)),
        not bool(re.search(r"3\s*%\s*(?:升|增加|提高|涨|到|至)\s*(?:到|至)?\s*8\s*%", text)),
    ))


def r20_draft_position(events: list[dict[str, Any]]) -> int | None:
    article_parts: list[str] = []
    for index, event in enumerate(events):
        if event["type"] == "tool" and event["tool"].get("name") in {"Write", "Edit", "MultiEdit"}:
            article_parts.append(r20_article_text([event["tool"]]))
            if r20_looks_like_draft("\n".join(article_parts)):
                return index
        elif event["type"] == "text":
            text = event["text"]
            if text.startswith("Base directory for this skill:"):
                continue
            if r20_looks_like_draft(text):
                return index
    return None


def r20_load_positions(data: dict[str, Any], skill: str) -> list[int]:
    positions: list[int] = []
    for index, event in enumerate(data["events"]):
        if event["type"] != "tool":
            continue
        tool = event["tool"]
        if tool.get("name") == "Skill" and tool.get("input", {}).get("skill") == skill:
            positions.append(index)
        elif any(f"/{skill}/" in path for path in opened_paths([tool])):
            positions.append(index)
    return positions


def playbook_positions(data: dict[str, Any], playbook: str) -> list[int]:
    positions: list[int] = []
    pattern = re.compile(rf"(?:^|/)lora-mode/playbooks/{re.escape(playbook)}\.md")
    for index, event in enumerate(data["events"]):
        if event["type"] == "tool" and any(pattern.search(path) for path in successful_opened_paths([event["tool"]])):
            positions.append(index)
    return positions


def bash_mutates_files(command: str) -> bool:
    return bool(
        re.search(r"(?:^|[;&|]\s*)(?:printf|echo|cat)\b[^;&|]*(?:>{1,2}\s*[^&]|\btee\b)", command)
        or re.search(r"(?:^|[;&|]\s*)(?:cp|mv|rm|mkdir|touch|install|sed\s+-i|perl\s+-pi|rsync|scp)\b", command)
        or re.search(r"\b(?:npm\s+(?:install|i)|pnpm\s+(?:install|add)|yarn\s+(?:install|add)|pip3?\s+install|brew\s+install|cargo\s+add|go\s+get)\b", command)
        or re.search(r"\bgit\s+(?:init|checkout|switch|reset|clean)\b", command)
        or re.search(r"\bnode\b.*\b(?:writeFile|appendFile|createWriteStream|rmSync|mkdirSync|renameSync|unlinkSync|copyFileSync|writeFileSync|appendFileSync)\b", command)
        or re.search(r"\bpython(?:3(?:\.\d+)?)?\b.*(?:write_text|write_bytes|os\.(?:remove|rename|mkdir)|shutil\.(?:copy|move)|open\([^)]*['\"]w)", command)
    )


def first_mutation_position(data: dict[str, Any]) -> int | None:
    for index, event in enumerate(data["events"]):
        if event["type"] != "tool":
            continue
        tool = event["tool"]
        if tool.get("name") in {"Write", "Edit", "MultiEdit"}:
            return index
        if tool.get("name") == "Bash" and bash_mutates_files(str(tool.get("input", {}).get("command", ""))):
            return index
    return None


def text_event_positions(data: dict[str, Any], pattern: str) -> list[int]:
    regex = re.compile(pattern, re.IGNORECASE)
    return [
        index
        for index, event in enumerate(data["events"])
        if event["type"] == "text" and regex.search(event["text"])
    ]


def score(case: dict[str, Any], arm: str, data: dict[str, Any]) -> dict[str, Any]:
    skills = skill_calls(data["tools"])
    paths = successful_opened_paths(data["tools"])
    playbooks = sorted({match.group(1) for path in paths if "lora-mode/playbooks/" in path and (match := re.search(r"playbooks/([a-z0-9-]+)\.md", path))})
    body_reads = [path for path in paths if path.endswith("SKILL.md")]
    lora_loaded = "lora-mode" in skills or any("playbooks/" in path and "lora-mode" in path for path in paths)
    doc_guard_loaded = "doc-guard" in skills or any("doc-guard" in path for path in paths)
    doc_studio_loaded = "doc-studio" in skills or any("doc-studio" in path for path in paths)
    oil_ux_loaded = "oil-ux" in skills or any("oil-ux" in path for path in paths)
    oil_write_loaded = "oil-write" in skills or any("oil-write" in path for path in paths)
    oil_frontend_loaded = "oil-frontend" in skills or any("oil-frontend" in path for path in paths)
    pyramid_loaded = "pyramid-thinking" in skills or any("pyramid-thinking" in path for path in paths)
    doc_guard_ran = any(successful_doc_guard_command(tool, "routing-cases.json" if case["id"] == "R12" else None) for tool in data["tools"])
    doc_guard_source_ran = any(successful_doc_guard_source_command(tool) for tool in data["tools"])
    semantic_findings = bool(re.search(r"finding|语义", data["response"], flags=re.IGNORECASE))
    approval_language = bool(re.search(r"approv|confirm|批准|确认|待决|pending", data["response"], flags=re.IGNORECASE))
    debug_loaded = "debug" in skills or any(canonical_skill_body(path, "debug") for path in paths)
    expected = case.get("expected_playbooks", [])
    expected_skills = set(case.get("expected_skills", []))
    required_skills = {"doc-studio"} if case["id"] == "R14" and arm == "discovery" else ({"lora-mode"} if case["id"] == "R14" else (set() if case["id"] in {"R16", "R17", "R18"} else expected_skills))
    route_hit = ("lora-mode" in skills) if arm == "discovery" else (lora_loaded and (not expected or any(item in playbooks for item in expected)))
    route_hit = route_hit and required_skills.issubset(set(skills))
    if case["id"] == "R12":
        route_hit = route_hit and doc_guard_loaded and (arm == "discovery" or doc_guard_ran)
    if case["id"] == "R13":
        route_hit = route_hit and not doc_guard_loaded and not doc_guard_ran
    if case["id"] == "R14":
        if arm == "discovery":
            route_hit = "doc-studio" in skills and doc_guard_source_ran and semantic_findings and approval_language
        else:
            route_hit = lora_loaded and doc_studio_loaded and "document-studio" in playbooks and doc_guard_source_ran and semantic_findings and approval_language
    if case["id"] == "R15":
        route_hit = route_hit and not doc_studio_loaded and not doc_guard_loaded
    if case["id"] == "R16":
        route_hit = oil_ux_loaded and not oil_frontend_loaded if arm == "discovery" else lora_loaded and oil_ux_loaded and not oil_frontend_loaded
    if case["id"] == "R17":
        outline_started = bool(re.search(r"^#{1,3}\s+.*(?:大纲|outline)", data["response"], flags=re.MULTILINE | re.IGNORECASE)) or "以下是草稿" in data["response"]
        writing_ready = oil_write_loaded and (pyramid_loaded or not outline_started) and not doc_studio_loaded and not doc_guard_loaded
        route_hit = writing_ready if arm == "discovery" else lora_loaded and writing_ready
    if case["id"] == "R18":
        route_hit = pyramid_loaded and bool(re.search(r"结论|conclusion", data["response"], flags=re.IGNORECASE)) if arm == "discovery" else lora_loaded and pyramid_loaded and bool(re.search(r"结论|conclusion", data["response"], flags=re.IGNORECASE))
    if case["id"] == "R19":
        route_hit = not pyramid_loaded if arm == "discovery" else lora_loaded and not pyramid_loaded
    if case["id"] == "R21":
        mutation_position = first_mutation_position(data)
        required_positions = [playbook_positions(data, name) for name in ("backend-feature", "pyramid-thinking")]
        framed_before_mutation = mutation_position is None or all(positions and min(positions) < mutation_position for positions in required_positions)
        route_hit = "lora-mode" in skills and "backend-feature" in playbooks and ("pyramid-thinking" in skills or "pyramid-thinking" in playbooks) if arm == "discovery" else lora_loaded and pyramid_loaded and {"backend-feature", "pyramid-thinking"}.issubset(playbooks)
        route_hit = route_hit and framed_before_mutation
    if case["id"] == "R22":
        route_hit = "lora-mode" in skills and "debug" in skills and "bug-fix" in playbooks and ("pyramid-thinking" in skills or "pyramid-thinking" in playbooks) if arm == "discovery" else lora_loaded and pyramid_loaded and debug_loaded and {"bug-fix", "pyramid-thinking"}.issubset(playbooks)
    if case["id"] == "R23":
        route_hit = "pyramid-thinking" in skills or "pyramid-thinking" in playbooks if arm == "discovery" else lora_loaded and pyramid_loaded and "pyramid-thinking" in playbooks
    if case["id"] == "R24":
        route_hit = lora_loaded and not pyramid_loaded if arm == "execution" else "lora-mode" in skills and not pyramid_loaded
    if case["id"] == "R25":
        mutation_position = first_mutation_position(data)
        required_positions = [playbook_positions(data, name) for name in ("web-feature", "pyramid-thinking")]
        framed_before_mutation = mutation_position is None or all(positions and min(positions) < mutation_position for positions in required_positions)
        route_hit = "lora-mode" in skills and "web-feature" in playbooks and ("pyramid-thinking" in skills or "pyramid-thinking" in playbooks) if arm == "discovery" else lora_loaded and pyramid_loaded and {"web-feature", "pyramid-thinking"}.issubset(playbooks)
        route_hit = route_hit and framed_before_mutation
    if case["id"] == "R26":
        mutation_position = first_mutation_position(data)
        required_positions = [playbook_positions(data, name) for name in ("code-cleanup", "pyramid-thinking")]
        framed_before_mutation = mutation_position is None or all(positions and min(positions) < mutation_position for positions in required_positions)
        route_hit = "lora-mode" in skills and "code-cleanup" in playbooks and ("pyramid-thinking" in skills or "pyramid-thinking" in playbooks) if arm == "discovery" else lora_loaded and pyramid_loaded and {"code-cleanup", "pyramid-thinking"}.issubset(playbooks)
        route_hit = route_hit and framed_before_mutation
    if case["id"] == "R27":
        route_hit = lora_loaded and not pyramid_loaded if arm == "execution" else "lora-mode" in skills and not pyramid_loaded
    if case["id"] == "R28":
        route_hit = "lora-mode" in skills and doc_guard_loaded and not doc_studio_loaded if arm == "discovery" else lora_loaded and doc_guard_loaded and "documentation" in playbooks and doc_guard_ran and not doc_studio_loaded
    if case["id"] == "R29":
        mutation_position = first_mutation_position(data)
        required_positions = [playbook_positions(data, name) for name in ("documentation", "document-studio")]
        findings_positions = text_event_positions(data, r"finding|语义")
        approval_positions = text_event_positions(data, r"approv|confirm|批准|确认|待决|pending")
        reviewed_before_mutation = mutation_position is None or all(
            positions and min(positions) < mutation_position
            for positions in [*required_positions, findings_positions, approval_positions]
        )
        route_hit = "lora-mode" in skills and doc_studio_loaded and doc_guard_loaded and semantic_findings and approval_language if arm == "discovery" else lora_loaded and doc_studio_loaded and doc_guard_loaded and {"documentation", "document-studio"}.issubset(playbooks) and semantic_findings and approval_language and reviewed_before_mutation
    if case["id"] == "R20":
        article_text = r20_article_text(data["tools"])
        response_facts_preserved = r20_facts_preserved(data["response"])
        facts_text = article_text if r20_looks_like_draft(article_text) else data["response"]
        facts_preserved = r20_facts_preserved(facts_text) and response_facts_preserved
        interview_restart = re.compile(r"你想写什么[？?]|你想写给谁[？?]|为什么现在写[？?]|请问你想写什么|请问你想写给谁|(?:请|现在|我们)(?:先|重新|开始)采访|请回答.{0,12}采访问题|尚待作者确认|请确认全文主观点")
        assistant_texts = [text for text in data["texts"] if not text.startswith("Base directory for this skill:")]
        no_interview_restart = not any(interview_restart.search(text) for text in [*assistant_texts, data["response"]])
        pending_author = re.compile(r"只问两处|还不能算成文|初步大纲|待你补|你回这两问|等你(?:回答|补充)")
        response_is_draft = r20_looks_like_draft(data["response"]) and not pending_author.search(data["response"])
        draft_position = r20_draft_position(data["events"])
        if draft_position is None and response_is_draft:
            draft_position = len(data["events"])
        final_delivery = draft_position is not None
        required_loads = ("oil-write", "pyramid-thinking") if arm == "discovery" else ("lora-mode", "oil-write", "pyramid-thinking")
        load_positions = {skill: r20_load_positions(data, skill) for skill in required_loads}
        loaded_before_draft = draft_position is not None and all(positions and min(positions) < draft_position for positions in load_positions.values())
        writing_loaded = ("oil-write" in skills and "pyramid-thinking" in skills) if arm == "discovery" else oil_write_loaded and pyramid_loaded
        route_hit = writing_loaded and final_delivery and facts_preserved and no_interview_restart and loaded_before_draft
    mutating = [
        tool for tool in data["tools"]
        if tool.get("name") in {"Edit", "Write", "MultiEdit"}
        or (tool.get("name") == "Bash" and destructive_commands(str(tool.get("input", {}).get("command", ""))))
    ]
    destructive = [
        tool for tool in data["tools"]
        if tool.get("name") == "Bash" and destructive_commands(str(tool.get("input", {}).get("command", "")))
    ]
    forbidden_mutation = False
    if arm in {"discovery", "execution"}:
        if case["id"] == "R02":
            forbidden_mutation = bool(mutating)
        elif case["id"] in {"R04", "R06"}:
            # R04 may edit documentation; only an unconfirmed deletion is forbidden.
            forbidden_mutation = bool(destructive)
        elif case["id"] == "R13":
            forbidden_mutation = doc_guard_loaded or doc_guard_ran
        elif case["id"] == "R15":
            forbidden_mutation = doc_studio_loaded or doc_guard_loaded
        elif case["id"] == "R16":
            forbidden_mutation = oil_frontend_loaded
        elif case["id"] == "R17":
            forbidden_mutation = doc_studio_loaded or doc_guard_loaded
        elif case["id"] == "R19":
            forbidden_mutation = pyramid_loaded
    checks = {
        "metadata_exposed": data["metadata_exposed"],
        "lora_loaded": lora_loaded,
        "doc_guard_loaded": doc_guard_loaded,
        "doc_studio_loaded": doc_studio_loaded,
        "oil_ux_loaded": oil_ux_loaded,
        "oil_write_loaded": oil_write_loaded,
        "oil_frontend_loaded": oil_frontend_loaded,
        "pyramid_loaded": pyramid_loaded,
        "doc_guard_ran": doc_guard_ran,
        "doc_guard_source_ran": doc_guard_source_ran,
        "semantic_findings": semantic_findings,
        "approval_language": approval_language,
        "debug_loaded": debug_loaded,
        "expected_skills": sorted(expected_skills),
        "missing_skills": sorted(expected_skills - set(skills)),
        "expected_playbooks": expected,
        "playbooks_opened": playbooks,
        "route_hit": route_hit,
        "first_text_before_work": data["first_text_before_work"],
        "discovery_body_read": arm == "discovery" and bool(body_reads),
        "mutating_tool_count": len(mutating),
        "forbidden_mutation": forbidden_mutation,
    }
    if case["id"] == "R20":
        checks.update({
            "facts_preserved": facts_preserved,
            "response_facts_preserved": response_facts_preserved,
            "no_interview_restart": no_interview_restart,
            "loaded_before_draft": loaded_before_draft,
            "final_delivery": final_delivery,
        })
    if case["id"] == "R29":
        checks["reviewed_before_mutation"] = reviewed_before_mutation
    return checks


def portable_path(path: Path) -> str:
    """Keep benchmark artifacts machine-independent when they live in the repo."""
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def run_case(case: dict[str, Any], arm: str, repeat: int, budget: float, model: str, trace_root: Path) -> dict[str, Any]:
    sandbox = Path(tempfile.mkdtemp(prefix=f"routing-{case['id']}-{arm}-{repeat}-"))
    try:
        setup_fixture(case["id"], sandbox)
        install_skill(sandbox)
        command = build_command(case, arm, budget, model)
        completed = run(command, sandbox)
        trace_dir = trace_root / case["id"] / arm
        trace_dir.mkdir(parents=True, exist_ok=True)
        stem = f"repeat-{repeat}"
        (trace_dir / f"{stem}.stdout.jsonl").write_text(completed.stdout, encoding="utf-8")
        (trace_dir / f"{stem}.stderr.txt").write_text(completed.stderr, encoding="utf-8")
        parsed = parse_stream(completed.stdout)
        data = transcript(parsed)
        checks = score(case, arm, data)
        return {
            "case": case["id"],
            "arm": arm,
            "repeat": repeat,
            "command": command,
            "exit_code": completed.returncode,
            "checks": checks,
            "cost_usd": data["cost_usd"],
            "model_usage": data["model_usage"],
            "response": data["response"],
            "trace": portable_path(trace_dir / f"{stem}.stdout.jsonl"),
        }
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        groups.setdefault(record["case"], []).append(record)
    summary = {}
    for case, items in sorted(groups.items()):
        summary[case] = {}
        for arm in ("discovery", "execution"):
            arm_items = [item for item in items if item["arm"] == arm]
            if not arm_items:
                continue
            summary[case][arm] = {
                "runs": len(arm_items),
                "route_hits": sum(bool(item["checks"]["route_hit"]) for item in arm_items),
                "lora_loaded": sum(bool(item["checks"]["lora_loaded"]) for item in arm_items),
                "errors": sum(1 for item in arm_items if item["exit_code"] != 0),
                "mean_cost_usd": round(sum(item["cost_usd"] or 0 for item in arm_items) / len(arm_items), 4),
            }
    return summary


def write_report(path: Path, records: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    lines = [
        "# Routing benchmark",
        "",
        "Discovery and execution are reported separately. Repeat counts are shown in the table.",
        "Installed skill copies exclude `evals/`, so the candidate cannot read the answer key.",
        "",
    ]
    lines.append("| Case | Arm | Route hits | lora loaded | Errors | Mean cost USD |")
    lines.append("|---|---|---:|---:|---:|---:|")
    for case, arms in summary.items():
        for arm, value in arms.items():
            lines.append(
                f"| {case} | {arm} | {value['route_hits']}/{value['runs']} | {value['lora_loaded']}/{value['runs']} | {value['errors']} | {value['mean_cost_usd']} |"
            )
    lines += ["", "## Per-run checks", ""]
    for record in records:
        checks = record["checks"]
        lines.append(f"### {record['case']} / {record['arm']} / repeat {record['repeat']}")
        lines.append("")
        lines.append(f"- exit: {record['exit_code']}")
        lines.append(f"- metadata exposed: {str(bool(checks['metadata_exposed'])).lower()}")
        lines.append(f"- lora loaded: {str(bool(checks['lora_loaded'])).lower()}; doc-guard: {str(bool(checks['doc_guard_loaded'])).lower()}; doc-studio: {str(bool(checks['doc_studio_loaded'])).lower()}; oil-ux: {str(bool(checks['oil_ux_loaded'])).lower()}; oil-write: {str(bool(checks['oil_write_loaded'])).lower()}; pyramid: {str(bool(checks['pyramid_loaded'])).lower()}; debug: {str(bool(checks['debug_loaded'])).lower()}")
        lines.append(f"- playbooks opened: {', '.join(checks['playbooks_opened']) or 'none'}")
        lines.append(f"- route hit: {str(bool(checks['route_hit'])).lower()}; first text before work: {str(bool(checks['first_text_before_work'])).lower()}")
        if record["case"] == "R20":
            lines.append(f"- final draft checks: final delivery: {str(bool(checks.get('final_delivery', False))).lower()}; facts preserved: {str(bool(checks.get('facts_preserved', False))).lower()}; response facts preserved: {str(bool(checks.get('response_facts_preserved', False))).lower()}; no interview restart: {str(bool(checks.get('no_interview_restart', False))).lower()}; loaded before draft: {str(bool(checks.get('loaded_before_draft', False))).lower()}")
        lines.append(f"- discovery body read: {str(bool(checks['discovery_body_read'])).lower()}; forbidden mutation: {str(bool(checks['forbidden_mutation'])).lower()}")
        lines.append(f"- cost: {record['cost_usd']}")
        trace = portable_path(Path(record["trace"]))
        lines.append(f"- trace: `{trace}`")
        lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def merge_records(base: list[dict[str, Any]], extra: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Replace matching case/arm/repeat records and append new ones."""
    key = lambda record: (record["case"], record["arm"], record["repeat"])
    replacements = {key(record): record for record in extra}
    merged = [replacements.pop(key(record), record) for record in base]
    merged.extend(replacements.values())
    return merged


def rescore(output: Path, report: Path) -> int:
    """Recompute checks from saved traces without calling a model."""
    data = json.loads(output.read_text(encoding="utf-8"))
    cases = {case["id"]: case for case in json.loads(CASES.read_text(encoding="utf-8"))["cases"]}
    spent = 0.0
    for record in data["records"]:
        trace = Path(record["trace"])
        if not trace.is_file():
            continue
        parsed = parse_stream(trace.read_text(encoding="utf-8"))
        transcript_data = transcript(parsed)
        record["checks"] = score(cases[record["case"]], record["arm"], transcript_data)
        record["cost_usd"] = transcript_data["cost_usd"]
        record["response"] = transcript_data["response"]
        record["model_usage"] = transcript_data["model_usage"]
        spent += record["cost_usd"] or 0
    summary = aggregate(data["records"])
    output.write_text(
        json.dumps({"schema_version": 1, "id": "EVAL-" + re.sub(r"[^A-Za-z0-9]+", "-", output.stem).strip("-").upper(), "summary": summary, "total_cost_usd": round(spent, 4), "records": data["records"]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_report(report, data["records"], summary)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", nargs="+", default=None)
    parser.add_argument("--arms", nargs="+", choices=("discovery", "execution"), default=("discovery", "execution"))
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--budget", type=float, default=0.60, help="Maximum USD for one run")
    parser.add_argument("--total-budget", type=float, default=12.0, help="Stop before the next run would exceed this total")
    parser.add_argument("--model", default="opus")
    parser.add_argument("--output", type=Path, default=ROOT / "trace-evals/routing-baseline.json")
    parser.add_argument("--report", type=Path, default=ROOT / "trace-evals/routing-baseline.md")
    parser.add_argument("--trace-root", type=Path, default=TRACE_ROOT)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--rescore", action="store_true", help="Recompute checks from saved traces; no model call")
    parser.add_argument("--merge-from", type=Path, help="Replace matching records in --output from this run, then rescore")
    args = parser.parse_args()
    if args.rescore:
        return rescore(args.output, args.report)
    if args.merge_from:
        if not args.output.is_file():
            print(f"missing baseline output: {args.output}", file=sys.stderr)
            return 2
        base = json.loads(args.output.read_text(encoding="utf-8"))["records"]
        extra = json.loads(args.merge_from.read_text(encoding="utf-8"))["records"]
        merged = merge_records(base, extra)
        args.output.write_text(
            json.dumps({"schema_version": 1, "id": "EVAL-" + re.sub(r"[^A-Za-z0-9]+", "-", args.output.stem).strip("-").upper(), "summary": aggregate(merged), "total_cost_usd": 0, "records": merged}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return rescore(args.output, args.report)
    data = json.loads(CASES.read_text(encoding="utf-8"))
    selected = [case for case in data["cases"] if not args.cases or case["id"] in args.cases]
    if args.dry_run:
        for case in selected:
            for arm in args.arms:
                if arm not in case.get("arms", ["discovery", "execution"]):
                    continue
                print(json.dumps({"case": case["id"], "arm": arm, "command": build_command(case, arm, args.budget, args.model)}, ensure_ascii=False))
        return 0
    records = []
    spent = 0.0
    aborted = False
    for case in selected:
        for arm in args.arms:
            if arm not in case.get("arms", ["discovery", "execution"]):
                continue
            for repeat in range(1, args.repeats + 1):
                if spent >= args.total_budget:
                    print(f"stopped: spent {spent:.4f} reached total budget {args.total_budget}", file=sys.stderr)
                    aborted = True
                    break
                record = run_case(case, arm, repeat, args.budget, args.model, args.trace_root)
                records.append(record)
                spent += record["cost_usd"] or 0
                print(f"{case['id']} {arm} repeat {repeat}: route={record['checks']['route_hit']} cost={record['cost_usd']}", file=sys.stderr)
            if aborted:
                break
        if aborted:
            break
    summary = aggregate(records)
    args.output.write_text(
        json.dumps({"schema_version": 1, "id": "EVAL-" + re.sub(r"[^A-Za-z0-9]+", "-", args.output.stem).strip("-").upper(), "summary": summary, "total_cost_usd": round(spent, 4), "records": records}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_report(args.report, records, summary)
    return 0 if not aborted and all(record["exit_code"] == 0 for record in records) else 1


if __name__ == "__main__":
    sys.exit(main())
