#!/usr/bin/env python3
"""Compare doc-guard findings with a baseline of pre-existing unchanged-line findings."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASELINE = ROOT / "trace-evals/doc-guard-baseline.json"
DOC_PATTERNS = ("*.md", "*.txt", "NOTICE", "*.json", "*.csv")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
SEVERITY_RANK = {"error": 3, "warning": 2, "suggestion": 1}


def relative_path(path: str, root: Path) -> str:
    candidate = Path(path)
    if candidate.is_absolute():
        try:
            return candidate.relative_to(root).as_posix()
        except ValueError:
            return candidate.as_posix()
    return Path(path).as_posix()


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def changed_documents(root: Path, base_sha: str) -> list[Path]:
    diff = git(root, "diff", "--name-only", "--diff-filter=ACDMR", base_sha, "--", *DOC_PATTERNS)
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "--", *DOC_PATTERNS)
    names = {line.strip() for line in (diff.stdout + "\n" + untracked.stdout).splitlines() if line.strip()}
    return sorted(path for path in (root / name for name in names) if path.is_file())


def changed_lines(root: Path, base_sha: str, relative: str) -> set[int]:
    tracked = git(root, "ls-files", "--error-unmatch", "--", relative)
    if tracked.returncode != 0:
        return set(range(1, 10**6))
    diff = git(root, "diff", "--unified=0", "--no-color", base_sha, "--", relative)
    lines: set[int] = set()
    for line in diff.stdout.splitlines():
        match = HUNK.match(line)
        if not match:
            continue
        start = int(match.group(1))
        count = int(match.group(2) or "1")
        if count > 0:
            lines.update(range(start, start + count))
    return lines


def source_text(lines: list[str], line_number: int | None) -> str:
    if line_number is None or line_number < 1 or line_number > len(lines):
        return ""
    line = lines[line_number - 1].rstrip("\r\n")
    if line.strip():
        return line
    before = next((lines[index].strip() for index in range(line_number - 2, -1, -1) if lines[index].strip()), "")
    after = next((lines[index].strip() for index in range(line_number, len(lines)) if lines[index].strip()), "")
    return f"<blank between {before!r} and {after!r}>"


def fingerprint(relative: str, finding: dict[str, Any], source: str) -> str:
    payload = "\0".join((relative, str(finding.get("tool", "")), str(finding.get("rule", "")), str(finding.get("severity", "")), source))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def run_check(root: Path, base_sha: str, paths: list[Path]) -> dict[str, Any]:
    command = [
        sys.executable,
        str(root / "skills/doc-guard/scripts/check.py"),
        "--full",
        "--strict",
        "--base-sha",
        base_sha,
        "--format",
        "json",
        *map(str, paths),
    ]
    completed = subprocess.run(command, cwd=root, capture_output=True, text=True)
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        print(completed.stdout, file=sys.stderr)
        print(completed.stderr, file=sys.stderr)
        raise SystemExit(f"doc-guard check did not return JSON: {error}") from error


def build_entries(root: Path, base_sha: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    file_cache: dict[str, list[str]] = {}
    line_cache: dict[str, set[int]] = {}
    grouped: dict[str, dict[str, Any]] = {}
    for finding in payload.get("findings", []):
        if finding.get("severity") != "error" or finding.get("rule") == "tool.failed" or finding.get("line") is None:
            continue
        relative = relative_path(str(finding["path"]), root)
        path = root / relative
        if relative not in file_cache:
            file_cache[relative] = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
            line_cache[relative] = changed_lines(root, base_sha, relative)
        line = int(finding["line"])
        if line in line_cache[relative]:
            continue
        source = source_text(file_cache[relative], line)
        key = fingerprint(relative, finding, source)
        entry = grouped.get(key)
        if entry is None:
            grouped[key] = {
                "fingerprint": key,
                "path": relative,
                "rule": finding["rule"],
                "severity": finding["severity"],
                "tool": finding.get("tool", ""),
                "source": source,
                "count": 1,
            }
        else:
            entry["count"] += 1
    return sorted(grouped.values(), key=lambda entry: (entry["path"], entry["rule"], entry["source"]))


def write_baseline(path: Path, entries: list[dict[str, Any]]) -> None:
    payload = {
        "version": 1,
        "id": "EVAL-DOC-GUARD-BASELINE",
        "description": "Pre-existing doc-guard error findings on unchanged lines; regenerate with tools/doc_guard_baseline.py --write-baseline.",
        "findings": entries,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_baseline(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise SystemExit(f"doc-guard baseline not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    findings = payload.get("findings")
    if not isinstance(findings, list):
        raise SystemExit(f"malformed doc-guard baseline: {path}")
    return findings


def filter_payload(root: Path, payload: dict[str, Any], entries: list[dict[str, Any]], base_sha: str) -> tuple[dict[str, Any], int, int, list[dict[str, Any]]]:
    remaining_counts: Counter[str] = Counter()
    for entry in entries:
        remaining_counts[str(entry["fingerprint"])] += int(entry.get("count", 1))
    remaining: list[dict[str, Any]] = []
    suppressed = 0
    suppressed_by_tool: Counter[str] = Counter()
    changed_cache: dict[str, set[int]] = {}
    for finding in payload.get("findings", []):
        if finding.get("rule") == "tool.failed" and finding.get("line") is None:
            remaining.append(finding)
            continue
        relative = relative_path(str(finding["path"]), root)
        line = finding.get("line")
        if line is None:
            remaining.append(finding)
            continue
        if relative not in changed_cache:
            changed_cache[relative] = changed_lines(root, base_sha, relative)
        if int(line) in changed_cache[relative]:
            remaining.append(finding)
            continue
        path = root / relative
        lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        key = fingerprint(relative, finding, source_text(lines, int(line)))
        if remaining_counts[key] > 0:
            remaining_counts[key] -= 1
            suppressed += 1
            suppressed_by_tool[str(finding.get("tool", ""))] += 1
        else:
            remaining.append(finding)
    active_tools = {str(finding.get("tool", "")) for finding in remaining if finding.get("rule") != "tool.failed"}
    filtered: list[dict[str, Any]] = []
    for finding in remaining:
        if finding.get("rule") == "tool.failed" and finding.get("line") is None:
            tool = str(finding.get("tool", ""))
            if suppressed_by_tool[tool] > 0 and tool not in active_tools:
                suppressed += 1
                continue
        filtered.append(finding)
    resolved = [entry for entry in entries if remaining_counts[str(entry["fingerprint"])] > 0]
    summary = payload.setdefault("summary", {})
    fail_on = str(summary.get("fail_on", "error"))
    threshold = SEVERITY_RANK.get(fail_on, SEVERITY_RANK["error"])
    failures = [finding for finding in filtered if SEVERITY_RANK.get(str(finding.get("severity")), 0) >= threshold]
    summary["findings"] = len(filtered)
    summary["failures"] = len(failures)
    per_file: dict[str, list[int]] = {}
    for finding in filtered:
        relative = relative_path(str(finding["path"]), root)
        bucket = per_file.setdefault(relative, [0, 0])
        bucket[0] += 1
        if SEVERITY_RANK.get(str(finding.get("severity")), 0) >= threshold:
            bucket[1] += 1
    for entry in summary.get("files", []):
        counts = per_file.get(str(entry["path"]), [0, 0])
        entry["findings"] = counts[0]
        entry["failures"] = counts[1]
    payload["findings"] = filtered
    return payload, suppressed, len(failures), resolved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--base-sha", default="HEAD")
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--write-baseline", type=Path)
    parser.add_argument("--changed", action="store_true", help="Check documents changed since --base-sha")
    parser.add_argument("--format", choices=("json", "text"), default="text")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    paths = [path if path.is_absolute() else root / path for path in args.paths]
    if not paths and args.changed:
        paths = changed_documents(root, args.base_sha)
    if not paths:
        print("doc-guard baseline: no documents to check")
        return 0
    payload = run_check(root, args.base_sha, paths)
    if args.write_baseline:
        entries = build_entries(root, args.base_sha, payload)
        write_baseline(args.write_baseline, entries)
        print(f"doc-guard baseline: wrote {len(entries)} entries ({sum(int(entry['count']) for entry in entries)} findings) to {args.write_baseline}")
        return 0
    entries = load_baseline(args.baseline)
    payload, suppressed, failures, resolved = filter_payload(root, payload, entries, args.base_sha)
    print(
        f"doc-guard baseline: suppressed {suppressed} pre-existing finding(s), {len(payload['findings'])} finding(s) remain, "
        f"{failures} failure(s), {len(resolved)} resolved baseline entry(ies)",
        file=sys.stderr,
    )
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for finding in payload["findings"]:
            print(f"{finding['path']}:{finding.get('line') or 1}: {finding['severity']}: {finding['rule']}: {finding['message']}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
