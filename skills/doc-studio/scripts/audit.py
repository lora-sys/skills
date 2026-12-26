#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path.cwd().resolve()
DOC_GUARD = SKILL_DIR.parent / "doc-guard/scripts/check.py"
MARKDOWN_CONFIG = SKILL_DIR / ".markdownlint-cli2.jsonc"
VALE_CONFIG = SKILL_DIR / "vale.ini"
MARKDOWN_BIN = SKILL_DIR / "node_modules/.bin/markdownlint-cli2"

SPEC = importlib.util.spec_from_file_location("doc_guard_check", DOC_GUARD)
assert SPEC and SPEC.loader
guard = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = guard
SPEC.loader.exec_module(guard)


def run(command: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd or REPO_ROOT, text=True, capture_output=True, check=False)


def expand(paths: list[str]) -> list[Path]:
    result = []
    for raw in paths:
        path = Path(raw)
        if not path.is_absolute():
            path = REPO_ROOT / path
        if path.is_dir():
            result.extend(sorted(item for item in path.rglob("*") if item.is_file() and item.suffix.lower() in {".md", ".json", ".csv"}))
        else:
            result.append(path)
    return list(dict.fromkeys(path.resolve() for path in result))


def finding(tool: str, path: Path, rule: str, severity: str, message: str, line: int | None = None, column: int | None = None, **extra: Any) -> dict:
    return {"tool": tool, "path": str(path), "rule": rule, "severity": severity, "message": message, "line": line, "column": column, **extra}


def doc_guard(paths: list[Path], base_sha: str = "HEAD") -> tuple[list[dict], dict]:
    completed = run(["python3", str(DOC_GUARD), *map(str, paths), "--base-sha", base_sha, "--format", "json"])
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return [finding("doc-guard", Path("."), "parse", "error", completed.stderr or completed.stdout)], {"exit_code": completed.returncode}
    fields = ("location", "suggestion", "evidence", "reason", "file_lines", "source_line", "range_unit")
    findings = [finding("doc-guard", Path(item["path"]), item["rule"], item["severity"], item["message"], item.get("line"), item.get("column"), **{key: item[key] for key in fields if key in item}) for item in payload.get("findings", [])]
    return findings, {"exit_code": completed.returncode, "summary": payload.get("summary")}


def markdownlint(paths: list[Path]) -> tuple[list[dict], dict]:
    if not MARKDOWN_BIN.exists():
        return [], {"status": "skipped", "reason": "markdownlint-cli2 is not installed"}
    completed = run([str(MARKDOWN_BIN), "--config", str(MARKDOWN_CONFIG), *map(str, paths)], SKILL_DIR)
    findings = []
    for line in (completed.stdout + "\n" + completed.stderr).splitlines():
        match = re.match(r"(.+?):(\d+)(?::(\d+))?\s+(error|warning)\s+(\S+)\s+(.+)", line)
        if match:
            path = Path(match.group(1))
            if not path.is_absolute():
                path = (SKILL_DIR / path).resolve()
            findings.append(finding("markdownlint", path, match.group(5), match.group(4), match.group(6), int(match.group(2)), int(match.group(3)) if match.group(3) else None))
    status = "failed" if completed.returncode != 0 else "ran"
    if completed.returncode != 0 and not findings:
        message = completed.stderr.strip() or completed.stdout.strip() or f"markdownlint exited {completed.returncode} without findings"
        findings.append(finding("markdownlint", Path("."), "process", "error", message))
    return findings, {"exit_code": completed.returncode, "status": status}


def vale(paths: list[Path]) -> tuple[list[dict], dict]:
    if not shutil.which("vale"):
        return [], {"status": "skipped", "reason": "vale is not installed"}
    completed = run(["vale", "--config", str(VALE_CONFIG), "--output=JSON", *map(str, paths)], SKILL_DIR)
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return [finding("vale", Path("."), "parse", "error", completed.stderr or completed.stdout)], {"exit_code": completed.returncode}
    findings = []
    for file, items in payload.items():
        for item in items:
            findings.append(finding("vale", Path(file), item.get("Check", "vale"), item.get("Severity", "warning"), item.get("Message", ""), item.get("Line"), item.get("Span", [None])[0]))
    return findings, {"exit_code": completed.returncode, "status": "ran"}


def lychee(paths: list[Path]) -> tuple[list[dict], dict]:
    if not shutil.which("lychee"):
        return [], {"status": "skipped", "reason": "lychee is not installed"}
    completed = run(["lychee", "--offline", "--format", "json", "--no-progress", "--root-dir", str(REPO_ROOT), *map(str, paths)])
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return [finding("lychee", Path("."), "parse", "error", completed.stderr or completed.stdout)], {"exit_code": completed.returncode}
    findings = []
    for item in payload.get("failures", []):
        findings.append(finding("lychee", Path(item.get("file", ".")), "link", "error", item.get("message", item.get("url", "broken link")), item.get("line")))
    return findings, {"exit_code": completed.returncode, "status": "ran"}


def json_schema(paths: list[Path]) -> tuple[list[dict], dict]:
    if importlib.util.find_spec("check_jsonschema") is None:
        return [], {"status": "skipped", "reason": "check-jsonschema is not installed"}
    findings = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
            if path.suffix.lower() == ".json":
                json.loads(text)
            _, contract = guard.select_contract(path, text, json.loads((guard.SKILL_DIR / "references/contracts.json").read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            findings.append(finding("check-jsonschema" if path.suffix.lower() == ".json" else "frictionless", path, "json-parse" if path.suffix.lower() == ".json" else "csv-parse", "error", str(exc)))
            continue
        schema_name = contract.get("schema")
        if not schema_name:
            continue
        schema = guard.SKILL_DIR / "schemas" / schema_name
        completed = run([sys.executable, "-m", "check_jsonschema", "--schemafile", str(schema), str(path)])
        if completed.returncode != 0:
            findings.append(finding("check-jsonschema", path, "schema", "error", completed.stdout.strip() or completed.stderr.strip()))
    return findings, {"status": "ran"}


def csv_schema(paths: list[Path]) -> tuple[list[dict], dict]:
    if importlib.util.find_spec("frictionless") is None:
        return [], {"status": "skipped", "reason": "frictionless is not installed"}
    findings = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
            if path.suffix.lower() == ".json":
                json.loads(text)
            _, contract = guard.select_contract(path, text, json.loads((guard.SKILL_DIR / "references/contracts.json").read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            findings.append(finding("check-jsonschema" if path.suffix.lower() == ".json" else "frictionless", path, "json-parse" if path.suffix.lower() == ".json" else "csv-parse", "error", str(exc)))
            continue
        schema_name = contract.get("schema")
        if not schema_name:
            continue
        source_schema = json.loads((guard.SKILL_DIR / "schemas" / schema_name).read_text(encoding="utf-8"))
        fields = []
        for column in source_schema.get("columns", []):
            field = {"name": column["name"], "type": column.get("type", "string")}
            constraints = {}
            if column.get("required"):
                constraints["required"] = True
            if "enum" in column:
                constraints["enum"] = column["enum"]
            if constraints:
                field["constraints"] = constraints
            fields.append(field)
        with path.open("r", encoding="utf-8", newline="") as handle:
            header = next(csv.reader(handle), [])
        required_names = {column["name"] for column in source_schema.get("columns", []) if column.get("required")}
        for name in sorted(required_names - set(header)):
            findings.append(finding("frictionless", path, "table-schema", "error", f"Missing required column: {name}"))
        fields = [field for field in fields if field["name"] in header]
        with tempfile.TemporaryDirectory(prefix=".doc-guard-", dir=REPO_ROOT) as tmp:
            schema_path = Path(tmp) / "table-schema.json"
            schema_path.write_text(json.dumps({"fields": fields}), encoding="utf-8")
            data_path = path.relative_to(REPO_ROOT).as_posix() if path.is_relative_to(REPO_ROOT) else str(path)
            schema_arg = schema_path.relative_to(REPO_ROOT).as_posix()
            completed = run([sys.executable, "-m", "frictionless", "validate", data_path, "--schema", schema_arg])
        if completed.returncode != 0:
            findings.append(finding("frictionless", path, "table-schema", "error", completed.stdout.strip() or completed.stderr.strip()))
    return findings, {"status": "ran"}


def render(findings: list[dict], tools: dict, output_format: str) -> None:
    if output_format == "json":
        print(json.dumps({"summary": {"findings": len(findings), "errors": sum(1 for item in findings if item["severity"] == "error")}, "tools": tools, "findings": findings}, ensure_ascii=False, indent=2))
        return
    for item in findings:
        location = item["path"]
        if item.get("line"):
            location += f":{item['line']}"
        print(f"{location}: {item['severity']} [{item['tool']}:{item['rule']}] {item['message']}")
    print(f"doc-studio audit: {len(findings)} finding(s)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--strict", action="store_true", help="Fail when a required tool is skipped")
    parser.add_argument("--base-sha", default="HEAD", help="Git revision used to identify committed deletions")
    parser.add_argument("--repo-root", type=Path, default=Path.cwd(), help="Repository root used by adapters and relative paths")
    parser.add_argument("--skip-doc-guard", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    global REPO_ROOT
    REPO_ROOT = args.repo_root.resolve()
    guard.REPO_ROOT = REPO_ROOT
    paths = expand(args.paths)
    existing = [path for path in paths if path.exists()]
    markdown = []
    for path in existing:
        if path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path
        # Archify is an upstream mirror; its docs keep upstream prose instead of this repo's lint rules.
        archify_upstream = rel.parts[:2] == ("skills", "archify")
        upstream_reference = archify_upstream or (
            rel.parts[:2] in {("skills", "oil-ux"), ("skills", "oil-motion-effect")}
            and ("references" in rel.parts or path.name == "README.md")
        )
        if not upstream_reference:
            markdown.append(path)
    json_paths = [path for path in existing if path.suffix.lower() == ".json"]
    csv_paths = [path for path in existing if path.suffix.lower() == ".csv"]
    findings = []
    tools = {}
    for name, function, inputs in [
        ("doc-guard", lambda inputs: doc_guard(inputs, args.base_sha), paths),
        ("markdownlint", markdownlint, markdown),
        ("vale", vale, markdown),
        ("lychee", lychee, markdown),
        ("check-jsonschema", json_schema, json_paths),
        ("frictionless", csv_schema, csv_paths),
    ]:
        if name == "doc-guard" and args.skip_doc_guard:
            continue
        if not inputs:
            continue
        result, status = function(inputs)
        findings.extend(result)
        tools[name] = status
        if args.strict and status.get("status") == "skipped":
            findings.append(finding(name, Path("."), "tool.missing", "error", status.get("reason", "required tool is unavailable")))
        elif args.strict and status.get("status") == "failed":
            findings.append(finding(name, Path("."), "tool.failed", "error", f"{name} exited {status.get('exit_code', 'nonzero')}"))
    render(findings, tools, args.format)
    return 1 if any(item["severity"] == "error" for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
