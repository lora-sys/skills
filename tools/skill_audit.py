#!/usr/bin/env python3
"""Audit skill structure, local references, and resident context budgets."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)
INLINE_REF_RE = re.compile(r"`((?:playbooks|references)/[^`]+|\.\./[^`]+/SKILL\.md)`")
STEP_REF_RE = re.compile(
    r"`(?P<target>(?:playbooks|references)/[a-z0-9-]+\.md)`\s*步骤\s*"
    r"(?P<start>\d+)(?:\s*[–-]\s*(?P<end>\d+))?"
)
NUMBERED_STEP_RE = re.compile(r"^\d+\.\s+\*\*", re.MULTILINE)
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
SKIP_LINK_PREFIXES = ("http://", "https://", "mailto:", "source:", "node:", "route:", "skill:", "tool:")
ARTIFACT_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
ARTIFACT_NAMES = {".DS_Store"}
ARTIFACT_SUFFIXES = {".pyc", ".pyo"}
MIRRORS = ("oil-frontend", "oil-ui")


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    path: str
    line: int
    message: str


def top_level_scalar(frontmatter: str, key: str) -> str | None:
    """Read a top-level scalar without adding a YAML dependency."""
    lines = frontmatter.splitlines()
    for index, line in enumerate(lines):
        match = re.match(rf"^{re.escape(key)}:\s*(.*)$", line)
        if not match:
            continue
        value = match.group(1).strip()
        if value in ("|", ">", "|-", ">-"):
            continuation: list[str] = []
            for child in lines[index + 1 :]:
                if child and not child[0].isspace():
                    break
                continuation.append(child.strip())
            return " ".join(part for part in continuation if part).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            return value[1:-1]
        return value
    return None


def strip_scalar_comment(value: str) -> str:
    if value.startswith(("'", '"')):
        return value
    return re.split(r"\s+#", value, maxsplit=1)[0].rstrip()


def parse_frontmatter(text: str) -> tuple[str | None, str | None, str | None]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None, None, None
    frontmatter = match.group(1)
    return (
        frontmatter,
        strip_scalar_comment(top_level_scalar(frontmatter, "name") or ""),
        strip_scalar_comment(top_level_scalar(frontmatter, "description") or ""),
    )


def tracked_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=root,
        check=True,
        capture_output=True,
    )
    return [item.decode("utf-8", "surrogateescape") for item in result.stdout.split(b"\0") if item]


def is_mirror(path: Path, root: Path) -> bool:
    try:
        relative = path.relative_to(root)
    except ValueError:
        return False
    return len(relative.parts) > 1 and relative.parts[0] == "skills" and relative.parts[1] in MIRRORS


def add(findings: list[Finding], rule: str, path: Path, line: int, message: str, severity: str = "error") -> None:
    findings.append(Finding(rule, severity, path.as_posix(), line, message))


def check_frontmatter(path: Path, text: str, findings: list[Finding]) -> None:
    frontmatter, name, description = parse_frontmatter(text)
    if frontmatter is None:
        add(findings, "frontmatter", path, 1, "Missing or unclosed YAML frontmatter")
        return
    if not name:
        add(findings, "frontmatter", path, 1, "Missing top-level name")
    elif not NAME_RE.fullmatch(name):
        add(findings, "frontmatter", path, 1, f"Invalid skill name: {name!r}")
    elif name != path.parent.name:
        add(findings, "name-match", path, 1, f"name {name!r} does not match directory {path.parent.name!r}")
    if not description:
        add(findings, "frontmatter", path, 1, "Missing top-level description")
    elif len(description) > 1024:
        add(findings, "description-length", path, 1, f"Description is {len(description)} characters; maximum is 1024")


def outside_code_lines(text: str) -> Iterable[tuple[int, str]]:
    """Yield lines outside fenced code; keep inline examples eligible for path checks."""
    fence: str | None = None
    for number, line in enumerate(text.splitlines(), 1):
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token.startswith(fence) and not line[marker.end():].strip():
                fence = None
            continue
        if fence is None:
            yield number, line


def route_fragments(text: str) -> Iterable[tuple[int, str]]:
    text = re.sub(r"<!--.*?(?:-->|\Z)", lambda m: "\n" * m[0].count("\n"), text, flags=re.DOTALL)
    for number, line in outside_code_lines(text):
        if line.startswith(("    ", "\t")):
            continue
        line = line.strip()
        if line.startswith("|"):
            cells = line.split("|", 3)
            if len(cells) >= 3:
                yield number, cells[2].strip()
        elif "→" in line:
            yield number, line.split("→", 1)[1].strip()
        elif re.fullmatch(r"`?skill:[a-z0-9-]+`?", line):
            yield number, line


OPTIONAL_SKILLS = {"frontend-design"}


def check_lora_mode_resolution(
    path: Path, text: str, skill_root: Path, internal_names: set[str], packaged_skills: set[str], findings: list[Finding]
) -> None:
    primary_router = path.name in {"SKILL.md", "routing-matrix.md"}
    fragments = (
        route_fragments(text)
        if primary_router
        else ((number, line) for number, line in enumerate(text.splitlines(), 1))
    )
    flagged: set[tuple[int, str]] = set()
    for number, fragment in fragments:
        for token in re.findall(r"`([^`]+)`", fragment):
            target = token.split("#", 1)[0]
            if target.startswith(("playbooks/", "references/", "skill:")):
                continue
            if target == path.stem:
                continue
            unqualified_route = primary_router and re.fullmatch(
                r"[a-z0-9]+(?:-[a-z0-9]+)*", target
            )
            if unqualified_route or target in internal_names:
                flagged.add((number, token))
                add(
                    findings,
                    "lora-mode-resolution",
                    path,
                    number,
                    f"Qualify route target {token!r} as a playbook, reference, or skill:<name>",
                )
    for number, line in outside_code_lines(text):
        for token in re.findall(r"`([^`]+)`", line):
            if (number, token) in flagged:
                continue
            target = token.split("#", 1)[0]
            if "<" in target or ">" in target:
                continue
            if target.startswith(("../references/", "../playbooks/")):
                add(findings, "lora-mode-resolution", path, number,
                    f"Use skill-root-relative reference instead of {token!r}")
            elif target.startswith(("playbooks/", "references/")):
                if not (skill_root / target).is_file():
                    add(findings, "lora-mode-resolution", path, number,
                        f"Missing lora-mode target: {token!r}")
            elif target.startswith("skill:"):
                name = target.removeprefix("skill:")
                if name and name not in OPTIONAL_SKILLS and name not in packaged_skills:
                    add(findings, "lora-mode-resolution", path, number,
                        f"Missing packaged skill for {token!r}")
            elif re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*\.md", target) and target[:-3] in internal_names:
                add(findings, "lora-mode-resolution", path, number,
                    f"Qualify internal file {token!r} with playbooks/ or references/")
            elif target in packaged_skills:
                add(findings, "lora-mode-resolution", path, number,
                    f"Qualify skill {token!r} as skill:<name>")


def check_step_references(path: Path, text: str, base: Path, findings: list[Finding]) -> None:
    """Catch cross-file step numbers that no longer exist in the target."""
    for number, line in outside_code_lines(text):
        for match in STEP_REF_RE.finditer(line):
            target = base / match.group("target")
            if not target.is_file():
                continue
            steps = len(NUMBERED_STEP_RE.findall(target.read_text(encoding="utf-8")))
            end = int(match.group("end") or match.group("start"))
            if end > steps:
                add(
                    findings,
                    "step-reference",
                    path,
                    number,
                    f"{match.group('target')} has {steps} numbered steps, reference uses {end}",
                )


def check_inline_references(path: Path, text: str, base: Path, findings: list[Finding]) -> None:
    for number, line in outside_code_lines(text):
        for target in INLINE_REF_RE.findall(line):
            if "<" in target or ">" in target:
                continue
            candidate = (path.parent if target.startswith("../") else base) / target.split("#", 1)[0]
            if not candidate.exists():
                add(findings, "inline-reference", path, number, f"Missing local reference: {target}")


def clean_link_target(raw: str) -> str | None:
    target = raw.strip().split(" \"", 1)[0].strip("<>")
    if not target or target.startswith(("#", "/")) or target.startswith(SKIP_LINK_PREFIXES):
        return None
    if re.search(r"[{}*$]", target):
        return None
    return target.split("#", 1)[0]


def check_markdown_links(path: Path, text: str, findings: list[Finding]) -> None:
    for number, line in outside_code_lines(text):
        line = re.sub(r"`[^`]*`", "", line)
        for raw in LINK_RE.findall(line):
            target = clean_link_target(raw)
            if target and not (path.parent / target).exists():
                add(findings, "local-link", path, number, f"Missing local link target: {target}")


def check_budget(path: Path, policy: dict, findings: list[Finding]) -> None:
    if not path.exists():
        add(findings, "budget-file", path, 1, "Configured resident file does not exist")
        return
    raw = path.read_bytes()
    lines = len(raw.decode("utf-8").splitlines())
    size = len(raw)
    max_lines = policy.get("max_lines")
    max_bytes = policy.get("max_bytes")
    if max_lines is not None and lines > max_lines:
        add(findings, "line-budget", path, max_lines + 1, f"{lines} lines exceeds maximum {max_lines}")
    if max_bytes is not None and size > max_bytes:
        add(findings, "byte-budget", path, 1, f"{size} bytes exceeds maximum {max_bytes}")


def normalized_statement(line: str) -> str | None:
    line = line.strip()
    if not line.startswith(("- ", "* ")) or len(line) < 50:
        return None
    return re.sub(r"\s+", " ", line)


def check_duplicates(paths: list[Path], findings: list[Finding]) -> None:
    seen: dict[str, Path] = {}
    for path in paths:
        if not path.exists():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            statement = normalized_statement(line)
            if statement is None:
                continue
            if statement in seen:
                add(findings, "duplicate-statement", path, number, f"Repeated from {seen[statement].as_posix()}")
            else:
                seen[statement] = path


def check_tracked_artifacts(root: Path, findings: list[Finding]) -> None:
    for relative in tracked_files(root):
        path = Path(relative)
        if path.name in ARTIFACT_NAMES or any(part in ARTIFACT_PARTS for part in path.parts) or path.suffix in ARTIFACT_SUFFIXES:
            add(findings, "tracked-artifact", path, 1, "Tracked build or test artifact")


def check_mirror_changes(root: Path, base: str, findings: list[Finding]) -> None:
    paths = [f"skills/{name}" for name in MIRRORS]
    try:
        changed = subprocess.check_output(
            ["git", "diff", "--name-only", "--no-renames", "-z", base, "--", *paths],
            cwd=root, text=True, stderr=subprocess.PIPE,
        )
        untracked = subprocess.check_output(
            ["git", "ls-files", "--others", "--exclude-standard", "-z", "--", *paths],
            cwd=root, text=True, stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as exc:
        add(findings, "mirror-change", Path("."), 1, f"Cannot compare against {base}: {exc.stderr.strip()}")
        return
    for relative in sorted(filter(None, (changed + untracked).split("\0"))):
        add(findings, "mirror-change", Path(relative), 1, "Upstream mirror changed outside the sync workflow")


def check_skill(directory: Path, root: Path, findings: list[Finding]) -> None:
    entry = directory / "SKILL.md"
    if not entry.is_file():
        add(findings, "missing-entry", entry, 1, "Skill directory must contain a top-level SKILL.md")
    mirror = is_mirror(entry, root)
    resources = [] if mirror else [
        path for folder in ("references", "playbooks")
        for path in sorted((directory / folder).rglob("*.md")) if path.is_file()
    ]
    if directory.name == "lora-mode":
        internal = {path.stem for path in resources}
        packaged = {path.parent.name for path in directory.parent.glob("*/SKILL.md") if path.is_file()}
    for path in [entry, *resources]:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if path == entry:
            check_frontmatter(path, text, findings)
        if mirror:
            continue
        if directory.name == "lora-mode":
            check_lora_mode_resolution(path, text, directory, internal, packaged, findings)
            check_step_references(path, text, directory, findings)
        check_inline_references(path, text, directory, findings)
        check_markdown_links(path, text, findings)


def audit(root: Path, policy_path: Path, base: str | None = None, *, skill: str | None = None) -> list[Finding]:
    root = root.resolve()
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    findings: list[Finding] = []
    if skill is not None:
        directory = root / "skills" / skill
        if not NAME_RE.fullmatch(skill) or not directory.is_dir():
            add(findings, "unknown-skill", root / "skills", 1, f"Unknown skill: {skill!r}")
            return findings
        check_skill(directory, root, findings)
        for relative, budget in policy["budgets"].items():
            if (root / relative).is_relative_to(directory):
                check_budget(root / relative, budget, findings)
        return findings

    for directory in sorted((root / "skills").iterdir()):
        if directory.is_dir():
            check_skill(directory, root, findings)
    for relative in policy.get("documentation", []):
        path = root / relative
        if not path.exists():
            add(findings, "missing-documentation", path, 1, "Configured documentation does not exist")
        elif not is_mirror(path, root):
            check_markdown_links(path, path.read_text(encoding="utf-8"), findings)
    for relative, budget in policy["budgets"].items():
        check_budget(root / relative, budget, findings)
    duplicate_paths = [root / item for item in policy["duplicate_scope"]]
    for pattern in policy.get("duplicate_globs", []):
        duplicate_paths.extend(sorted(root.glob(pattern)))
    check_duplicates(duplicate_paths, findings)
    check_tracked_artifacts(root, findings)
    if base:
        check_mirror_changes(root, base, findings)
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--policy", type=Path)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--base", help="Reject manual changes to upstream mirrors since this Git base")
    scope.add_argument("--skill", help="Check one skill's entry, references and budgets, not repository-wide rules")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    policy = args.policy or Path(__file__).with_name("audit-policy.json")
    base = args.base
    if base is None and args.skill is None:
        probe = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", "origin/main"],
            cwd=args.root,
            text=True,
            capture_output=True,
            check=False,
        )
        base = "origin/main" if probe.returncode == 0 else None
    findings = audit(args.root, policy, base, skill=args.skill)
    if args.json:
        print(json.dumps([asdict(item) for item in findings], ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item.severity}: {item.path}:{item.line}: [{item.rule}] {item.message}")
        errors = sum(item.severity == "error" for item in findings)
        warnings = len(findings) - errors
        print(f"\n{errors} error(s), {warnings} warning(s)")
    return 1 if any(item.severity == "error" for item in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
