#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "trace-evals" / "skill-test-map.json"

MODULE_SKILLS: dict[str, list[str]] = {
    "writing-quality": ["doc-guard", "doc-studio", "unslop", "engineering-writing", "technical-writing", "no-prose"],
    "routing-governance": ["lora-mode", "skill-creator", "code-review", "review-loop", "no-comments", "show-me-your-work", "reframe", "sharpen", "pyramid-thinking", "debug", "architect", "architecture-design", "modernize", "leaving-pr-comments", "lora-help"],
    "frontend": ["oil-ui", "oil-frontend", "oil-ux", "oil-motion-effect", "emil-design-eng", "make-bot-ui", "typescript-best-practices", "statechart"],
    "content-production": ["oil-write", "presentation-builder", "interactive-teaching-page", "html-communication", "lora-visual", "lora-icons", "generate-image", "ketchup", "ketchup-video", "figure-it-out", "archify"],
    "verification": ["functional-verification", "create-verification-skill", "maintain-verification-skill", "create-formal-verification-skill", "maintain-formal-verification-skill", "benchmark-checklist", "tdd"],
    "reasoning": ["how", "why", "blast-radius", "council", "interrogate", "grill-me-with-docs", "teach", "recall", "in-your-own-words", "correct", "bro", "automate-me", "arena", "reflect", "swarm"],
    "operations": ["remote-dev", "file-upload", "setup-lora-skills", "github-gem-seeker"],
    "principles": [],
}

SHARED_SUITES = [
    {"name": "ai-tone", "owner": "doc-guard", "consumers": ["unslop", "doc-studio"], "path": "trace-evals/ai-tone", "files": ["tools/ai_tone_benchmark.py", "tools/ai_tone_agreement.py", "tools/generate_ai_tone_corpora.py", "tools/test_ai_tone_benchmark.py", "tools/test_ai_tone_agreement.py", "tools/test_ai_tone_corpora.py", "tools/test_ai_style_catalog.py"], "commands": ["python3 tools/ai_tone_benchmark.py --corpus trace-evals/ai-tone/synthetic/dev.json", "python3 tools/ai_tone_benchmark.py --corpus trace-evals/ai-tone/synthetic/holdout.json", "python3 tools/ai_tone_benchmark.py", "python3 tools/ai_tone_benchmark.py --corpus trace-evals/ai-tone/adversarial.json", "python3 tools/generate_ai_tone_corpora.py --check --output-dir trace-evals/ai-tone/synthetic"]},
    {"name": "doc-quality", "owner": "doc-studio", "consumers": ["doc-guard"], "path": "trace-evals/doc-quality", "commands": ["python3 -m unittest tools.test_doc_quality_regression -v"]},
    {"name": "routing", "owner": "lora-mode", "consumers": ["skill-creator", "code-review"], "path": "trace-evals/routing-cases.json", "commands": ["python3 -m unittest tools.test_routing_benchmark tools.test_routing_cases -v"]},
    {"name": "repository-governance", "owner": "repository", "consumers": [], "path": "tools", "commands": ["python3 -m unittest discover -s tools -p 'test_*.py' -q"]},
]


def module_for(skill: str) -> str:
    if skill.startswith("principle-"):
        return "principles"
    for module, skills in MODULE_SKILLS.items():
        if skill in skills:
            return module
    return "general"


def files_under(path: Path) -> list[str]:
    if not path.exists():
        return []
    return sorted(str(item.relative_to(ROOT)) for item in path.rglob("*") if item.is_file() and "__pycache__" not in item.parts and item.suffix in {".py", ".json", ".md", ".yaml", ".yml"})


def build_map() -> dict[str, Any]:
    skills: list[dict[str, Any]] = []
    for directory in sorted((ROOT / "skills").iterdir()):
        if not directory.is_dir():
            continue
        name = directory.name
        tests = files_under(directory / "tests")
        evals = files_under(directory / "evals")
        commands = []
        if tests:
            commands.append(f"python3 -m unittest discover -s skills/{name}/tests -v")
        suites = [suite["name"] for suite in SHARED_SUITES if name == suite["owner"] or name in suite["consumers"]]
        skills.append({
            "name": name,
            "module": module_for(name),
            "status": "tested" if tests else "eval-only" if evals else "gap",
            "tests": tests,
            "evals": evals,
            "shared_suites": suites,
            "commands": commands,
        })
    return {
        "schema_version": 1,
        "id": "EVAL-SKILL-TEST-MAP",
        "description": "Top-down and bottom-up ownership map for skill tests, evals, and shared regression suites.",
        "modules": [{"name": name, "skills": sorted(skills)} for name, skills in MODULE_SKILLS.items()] + [{"name": "general", "skills": sorted(item["name"] for item in skills if item["module"] == "general")}],
        "skills": skills,
        "shared_suites": SHARED_SUITES,
    }


def validate(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    names = [item["name"] for item in payload["skills"]]
    if len(names) != len(set(names)):
        errors.append("duplicate skill entries")
    actual = {item.name for item in (ROOT / "skills").iterdir() if item.is_dir()}
    if set(names) != actual:
        errors.append(f"skill coverage mismatch: missing={sorted(actual - set(names))}, extra={sorted(set(names) - actual)}")
    for item in payload["skills"]:
        directory = ROOT / "skills" / item["name"]
        actual_tests = files_under(directory / "tests")
        actual_evals = files_under(directory / "evals")
        if actual_tests != item["tests"]:
            errors.append(f"{item['name']}: test inventory drift; run --write")
        if actual_evals != item["evals"]:
            errors.append(f"{item['name']}: eval inventory drift; run --write")
        for path in [*item["tests"], *item["evals"]]:
            if not (ROOT / path).is_file():
                errors.append(f"{item['name']}: missing {path}")
    for suite in payload["shared_suites"]:
        if not (ROOT / suite["path"]).exists():
            errors.append(f"{suite['name']}: missing {suite['path']}")
        for path in suite.get("files", []):
            if not (ROOT / path).is_file():
                errors.append(f"{suite['name']}: missing {path}")
    if payload != build_map():
        errors.append("map metadata drift; run --write")
    return errors


def render_skill(payload: dict[str, Any], name: str) -> str:
    item = next((entry for entry in payload["skills"] if entry["name"] == name), None)
    if item is None:
        return f"unknown skill: {name}"
    lines = [f"{item['name']} [{item['module']}] status={item['status']}", f"shared suites: {', '.join(item['shared_suites']) or 'none'}"]
    lines.extend(f"test: {path}" for path in item["tests"])
    lines.extend(f"eval: {path}" for path in item["evals"])
    lines.extend(f"command: {command}" for command in item["commands"])
    return "\n".join(lines)


def render_test(payload: dict[str, Any], value: str) -> str:
    path = (ROOT / value).resolve()
    for item in payload["skills"]:
        for candidate in [*item["tests"], *item["evals"]]:
            if (ROOT / candidate).resolve() == path:
                return f"{value} -> skill={item['name']} module={item['module']} status={item['status']} shared={','.join(item['shared_suites']) or 'none'}"
    for suite in payload["shared_suites"]:
        if value in suite.get("files", []):
            owner_module = "repository-governance" if suite["owner"] == "repository" else next(item["module"] for item in payload["skills"] if item["name"] == suite["owner"])
            return f"{value} -> suite={suite['name']} owner={suite['owner']} module={owner_module} consumers={','.join(suite['consumers']) or 'none'} commands={' | '.join(suite['commands'])}"
        suite_root = (ROOT / suite["path"]).resolve()
        if path == suite_root or suite_root in path.parents:
            owner_module = "repository-governance" if suite["owner"] == "repository" else next(item["module"] for item in payload["skills"] if item["name"] == suite["owner"])
            return f"{value} -> suite={suite['name']} owner={suite['owner']} module={owner_module} consumers={','.join(suite['consumers']) or 'none'} commands={' | '.join(suite['commands'])}"
    return f"unowned test path: {value}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit skill test and eval ownership from the top down or bottom up")
    parser.add_argument("--write", action="store_true", help="Regenerate the map from the filesystem")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--from-skill")
    parser.add_argument("--from-test")
    parser.add_argument("--gaps", action="store_true")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    if args.write:
        MAP_PATH.write_text(json.dumps(build_map(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {MAP_PATH.relative_to(ROOT)}")
        return 0
    payload = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    if args.from_skill:
        print(render_skill(payload, args.from_skill))
        return 0
    if args.from_test:
        print(render_test(payload, args.from_test))
        return 0
    if args.gaps:
        gaps = [item["name"] for item in payload["skills"] if item["status"] == "gap"]
        if args.format == "json":
            print(json.dumps(gaps, ensure_ascii=False, indent=2))
        else:
            print("\n".join(gaps))
        return 0
    errors = validate(payload)
    if args.format == "json":
        print(json.dumps({"errors": errors, "skills": len(payload["skills"]), "shared_suites": len(payload["shared_suites"])}, ensure_ascii=False, indent=2))
    else:
        for error in errors:
            print(f"error: {error}")
        counts: dict[str, int] = {}
        for item in payload["skills"]:
            counts[item["status"]] = counts.get(item["status"], 0) + 1
        print(f"skills={len(payload['skills'])} shared_suites={len(payload['shared_suites'])} status={json.dumps(counts, sort_keys=True)}")
        print(f"{len(errors)} error(s)")
    return 1 if errors or args.check and errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
