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


def compare(repo: Path, root: Path) -> tuple[list[Path], list[Path]]:
    drifted: list[Path] = []
    missing: list[Path] = []
    for entry in sorted((repo / "skills").glob("*/SKILL.md")):
        skill_dir = entry.parent
        target = root / skill_dir.name
        if not (target / "SKILL.md").is_file():
            missing.append(target)
            continue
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
                drifted.append(destination)
    return drifted, missing


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--install-root", action="append", type=Path, default=[])
    args = parser.parse_args(argv)
    repo = args.repo.resolve()
    roots = args.install_root or [Path(os.path.expanduser(item)) for item in DEFAULT_ROOTS]
    seen: set[Path] = set()
    skills = {entry.parent.name for entry in (repo / "skills").glob("*/SKILL.md")}
    drifted = missing = 0
    for root in roots:
        resolved = (repo / root).resolve()
        if resolved in seen or not resolved.is_dir():
            continue
        if not any((resolved / name).exists() or (resolved / name).is_symlink() for name in skills):
            continue
        seen.add(resolved)
        files, absent = compare(repo, resolved)
        for path in absent:
            print(f"MISSING: {path}")
        for path in files:
            print(f"DRIFT: {path}")
        drifted += len(files)
        missing += len(absent)
    if not seen:
        print("No install copies found.")
        return 0
    print(f"{drifted} drifted file(s), {missing} missing skill(s) across {len(seen)} install root(s).")
    return 1 if drifted or missing else 0


if __name__ == "__main__":
    sys.exit(main())
