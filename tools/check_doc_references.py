#!/usr/bin/env python3
"""Check inline repository paths and command entrypoints in root documents."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_FILES = ("README.md", "AGENTS.md", "CLAUDE.md")
FENCE_RE = re.compile(r"^\s*```")
INLINE_RE = re.compile(r"`([^`\n]+)`")
ROOT_FILES = {
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "NOTICE",
    "LICENSE",
    "documentation-manifest.json",
    "skills-lock.json",
}
TOP_NAMES = {"tools", "skills", "docs", "trace-evals", "assets", ".github"}
TOP_PREFIXES = tuple(f"{name}/" for name in TOP_NAMES)
COMMAND_PREFIXES = ("python3 ", "node ", "bash ", "sh ", "tools/", "skills/")


def is_repo_path(token: str) -> bool:
    if any(char in token for char in "<>*$~` "):
        return False
    if "://" in token:
        return False
    token = token.rstrip(".,;:)")
    if token.startswith((".agents/", ".claude/")):
        return False
    return token in ROOT_FILES or token in TOP_NAMES or token.startswith(TOP_PREFIXES)


def check_command(root: Path, command: str, label: str, line: int) -> list[str]:
    if any(char in command for char in "<>*$"):
        return []
    tokens = command.split()
    if not tokens or tokens[0].endswith("/"):
        return []
    first = tokens[0]
    if first in {"python3", "node", "bash", "sh"}:
        if len(tokens) < 2:
            return []
        script = tokens[1]
        rest = tokens[2:]
        if script == "-m" or not script.startswith(("tools/", "skills/")):
            return []
    elif first.startswith(("tools/", "skills/")):
        script = first
        rest = tokens[1:]
    else:
        return []
    script_path = root / script
    if not script_path.is_file():
        return [f"{label}:{line}: missing command entrypoint: {script}"]
    text = script_path.read_text(encoding="utf-8", errors="replace")
    findings: list[str] = []
    for token in rest:
        if token.startswith("--"):
            flag = token.split("=", 1)[0]
            if flag not in text:
                findings.append(f"{label}:{line}: flag {flag} not found in {script}")
        elif is_repo_path(token):
            target = root / token.rstrip(".,;:)")
            if not target.exists():
                findings.append(f"{label}:{line}: missing path argument: {token}")
    return findings


def check_file(root: Path, path: Path) -> list[str]:
    label = str(path.relative_to(root))
    findings: list[str] = []
    in_fence = False
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            command = raw.strip()
            if command.startswith("$ "):
                command = command[2:].strip()
            findings.extend(check_command(root, command, label, number))
            continue
        for match in INLINE_RE.finditer(raw):
            span = match.group(1).strip()
            if is_repo_path(span):
                target = root / span.rstrip(".,;:)")
                if not target.exists():
                    findings.append(f"{label}:{number}: missing path: {span}")
            if span.startswith(COMMAND_PREFIXES):
                findings.extend(check_command(root, span, label, number))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("files", nargs="*", default=list(DEFAULT_FILES))
    args = parser.parse_args(argv)
    root = args.root.resolve()
    findings: list[str] = []
    for name in args.files:
        path = root / name
        if not path.is_file():
            findings.append(f"{name}: file not found")
            continue
        findings.extend(check_file(root, path))
    for finding in findings:
        print(finding)
    print(f"{len(findings)} issue(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
