#!/usr/bin/env python3
"""Check changed documents. Only errors on unchanged lines may use the baseline."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BASELINE = Path(__file__).with_name("doc-guard-baseline.json")
DOC_PATTERNS = ("*.md", "*.txt", "NOTICE", "*.json", "*.csv")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True)


def changed_documents(root: Path, base: str) -> list[Path]:
    # Both names of a rename are needed to detect dangling references.
    diff = git(root, "diff", "--name-only", "-z", "--no-renames", base, "--", *DOC_PATTERNS)
    new = git(root, "ls-files", "-z", "--others", "--exclude-standard", "--", *DOC_PATTERNS)
    return sorted({root / name for name in (diff + new).split("\0") if name})


def unchanged_sources(root: Path, base: str, name: str) -> dict[int, str]:
    path = root / name
    if not path.is_file() or not git(root, "ls-files", "--", name):
        return {}
    diff = git(root, "diff", "--no-color", "--no-renames", "--unified=0", base, "--", name)
    lines = path.read_text(encoding="utf-8").splitlines()
    sources = dict(enumerate(lines, 1))
    # A blank line is identified by its nearest nonblank neighbors.
    previous = 0
    before = ""
    for number, line in enumerate([*lines, ""], 1):
        if line.strip() or number > len(lines):
            for blank in range(previous + 1, number):
                sources[blank] = f"<blank between {before!r} and {line.strip()!r}>"
            previous, before = number, line.strip()
    for start, length in HUNK.findall(diff):
        for number in range(int(start), int(start) + int(length or 1)):
            sources.pop(number, None)
    return sources


def remaining_findings(root: Path, base: str, findings: list[dict[str, Any]],
                       baseline: dict[str, list[list[Any]]]) -> list[dict[str, Any]]:
    # Each row is [tool, rule, source line, occurrence count].
    counts = Counter({(name, tool, rule, line): count for name, rows in baseline.items()
                      for tool, rule, line, count in rows})
    sources = {}
    remaining = []
    for finding in findings:
        path = Path(finding["path"])
        name = str(path.relative_to(root) if path.is_relative_to(root) else path)
        if (name not in baseline or finding["severity"] != "error" or not finding.get("line")
                or finding["rule"].startswith("tool.")):
            remaining.append(finding)
            continue
        if name not in sources:
            sources[name] = unchanged_sources(root, base, name)
        source = sources[name].get(finding["line"])
        key = (name, finding.get("tool"), finding["rule"], source)
        if source is not None and counts[key] > 0:
            counts[key] -= 1
        else:
            remaining.append(finding)
    return remaining


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-sha", required=True)
    base = parser.parse_args().base_sha
    paths = changed_documents(ROOT, base)
    if not paths:
        print("doc-guard: no changed documents")
        return 0
    command = [sys.executable, str(ROOT / "skills/doc-guard/scripts/check.py"), "--full", "--strict",
               "--base-sha", base, "--format", "json", *map(str, paths)]
    proc = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, text=True)
    if proc.returncode not in (0, 1) or not proc.stdout:
        raise SystemExit(f"doc-guard failed to produce a report (exit {proc.returncode})")
    findings = json.loads(proc.stdout)["findings"]
    if proc.returncode and not any(f["severity"] == "error" for f in findings):
        raise SystemExit("doc-guard failed without reporting an error")
    remaining = remaining_findings(ROOT, base, findings, json.loads(BASELINE.read_text()))
    failures = sum(f["severity"] == "error" for f in remaining)
    print(f"doc-guard: {len(paths)} path(s), {len(findings) - len(remaining)} suppressed, "
          f"{len(remaining)} finding(s), {failures} failure(s)")
    for f in remaining:
        print(f"{f['path']}:{f.get('line') or 1}: {f['severity']}: {f['rule']}: {f['message']}")
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
