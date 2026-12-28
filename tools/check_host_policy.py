#!/usr/bin/env python3
"""Check explicit-only invocation metadata across supported hosts."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)
BOOLEAN = re.compile(r"^\s*(true|false)\s*(?:#.*)?$", re.IGNORECASE | re.MULTILINE)
IMPLICIT_ALLOWED = frozenset(
    {
        "debug",
        "oil-ui",
        "oil-frontend",
        "oil-ux",
        "oil-motion-effect",
    }
)


@dataclass(frozen=True)
class Finding:
    path: str
    message: str


def scalar(frontmatter: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}:\s*(.*?)\s*$", frontmatter, re.MULTILINE)
    return match.group(1).strip().strip("\"'") if match else None


def boolean(frontmatter: str, key: str) -> bool | None:
    value = scalar(frontmatter, key)
    if value is None:
        return None
    return value.lower() == "true" if BOOLEAN.fullmatch(value) else None


def codex_implicit(path: Path) -> bool | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    match = re.search(r"^\s*allow_implicit_invocation:\s*(.*?)\s*$", text, re.MULTILINE)
    if not match or not BOOLEAN.fullmatch(match.group(1)):
        return None
    return match.group(1).lower() == "true"


def audit(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for skill in sorted((root / "skills").glob("*/SKILL.md")):
        text = skill.read_text(encoding="utf-8")
        match = FRONTMATTER.match(text)
        if not match:
            findings.append(Finding(str(skill.relative_to(root)), "missing frontmatter"))
            continue
        raw = scalar(match.group(1), "disable-model-invocation")
        disabled = boolean(match.group(1), "disable-model-invocation")
        if raw is not None and disabled is None:
            findings.append(Finding(str(skill.relative_to(root)), "invalid disable-model-invocation; expected true or false"))
            continue
        disabled = bool(disabled)
        name = skill.parent.name
        implicit = codex_implicit(skill.parent / "agents" / "openai.yaml")
        if disabled and implicit is not False:
            findings.append(Finding(str(skill.relative_to(root)), "explicit-only Claude skill needs agents/openai.yaml policy.allow_implicit_invocation: false"))
        if not disabled and implicit is False:
            findings.append(Finding(str(skill.relative_to(root)), "auto-routable Claude skill conflicts with Codex explicit-only policy"))
        if name in IMPLICIT_ALLOWED:
            if disabled:
                findings.append(Finding(str(skill.relative_to(root)), "debug and the four oil-* exception skills must keep implicit invocation"))
        elif not disabled:
            findings.append(
                Finding(
                    str(skill.relative_to(root)),
                    "skill must be explicit-only; only debug and oil-ui, oil-frontend, oil-ux, oil-motion-effect allow implicit invocation",
                )
            )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    findings = audit(args.root)
    for finding in findings:
        print(f"error: {finding.path}: {finding.message}")
    print(f"{len(findings)} error(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
