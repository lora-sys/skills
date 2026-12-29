#!/usr/bin/env python3
"""Compare skill source files in the working tree against local install copies."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_ROOTS = (
    "~/.agents/skills",
    "~/.codex/skills",
    "~/.config/opencode/skills",
    "~/.claude/skills",
    "~/.qoder-cn/skills",
    ".agents/skills",
    ".claude/skills",
)


def source_files(repo: Path, skill: str) -> list[str]:
    completed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", f"skills/{skill}"],
        cwd=repo,
        capture_output=True,
        text=False,
        check=False,
    )
    if completed.returncode != 0:
        message = completed.stderr.decode("utf-8", errors="replace").strip()
        raise SystemExit(message or "git ls-files failed")
    prefix = f"skills/{skill}/"
    return [
        item[len(prefix) :]
        for item in completed.stdout.decode("utf-8").split("\0")
        if item.startswith(prefix)
    ]


def compare(repo: Path, root: Path) -> tuple[list[str], int]:
    findings: list[str] = []
    copies = 0
    for skill_dir in sorted((repo / "skills").iterdir()):
        if not skill_dir.is_dir():
            continue
        target = root / skill_dir.name
        if not (target / "SKILL.md").is_file():
            continue
        copies += 1
        for relative in source_files(repo, skill_dir.name):
            source = skill_dir / relative
            destination = target / relative
            try:
                if source.is_file():
                    same = destination.is_file() and source.read_bytes() == destination.read_bytes()
                else:
                    same = not destination.exists()
            except OSError:
                same = False
            if not same:
                findings.append(f"DRIFT: {destination}")
    return findings, copies


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--install-root", action="append", type=Path, default=[])
    args = parser.parse_args(argv)
    repo = args.repo.resolve()
    roots = args.install_root or [Path(os.path.expanduser(item)) for item in DEFAULT_ROOTS]
    seen: set[Path] = set()
    checked = 0
    total = 0
    for root in roots:
        resolved = (repo / root).resolve() if not root.is_absolute() else root.resolve()
        if resolved in seen or not resolved.is_dir():
            continue
        seen.add(resolved)
        findings, copies = compare(repo, resolved)
        if not copies:
            continue
        checked += 1
        for finding in findings:
            print(finding)
        total += len(findings)
    if checked == 0:
        print("No install copies found.")
        return 0
    print(f"{total} drifted file(s) across {checked} install root(s).")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
