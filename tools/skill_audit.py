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


def check_frontmatter(path: Path, root: Path, findings: list[Finding]) -> None:
    text = path.read_text(encoding="utf-8")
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
                fence = token[0]
            elif token[0] == fence:
                fence = None
            continue
        if fence is None:
            yield number, line


def route_fragments(path: Path, text: str) -> Iterable[tuple[int, str]]:
    for number, line in enumerate(text.splitlines(), 1):
        if path.name == "routing-matrix.md" and line.startswith("|"):
            cells = line.split("|")
            if len(cells) >= 4:
                yield number, cells[2]
        elif "→" in line:
            yield number, line.split("→", 1)[1]


# Optional runtime skills may be referenced with a guard but are not packaged here.
OPTIONAL_SKILLS = {"frontend-design"}


def check_lora_mode_resolution(path: Path, findings: list[Finding], root: Path | None = None) -> None:
    text = path.read_text(encoding="utf-8")
    skill_root = next((ancestor for ancestor in path.parents if ancestor.name == "lora-mode"), path.parent)
    internal_names = {
        resource.stem
        for directory in ("playbooks", "references")
        for resource in (skill_root / directory).rglob("*.md")
    }
    if root is None:
        root = skill_root.parent.parent
    packaged_skills = {
        directory.name
        for directory in (root / "skills").iterdir()
        if directory.is_dir() and (directory / "SKILL.md").is_file()
    } if (root / "skills").is_dir() else set()
    primary_router = path.name in {"SKILL.md", "routing-matrix.md"}
    fragments = (
        route_fragments(path, text)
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
    # Form alone is not enough: qualified targets must exist, from the skill root.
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


def check_step_references(path: Path, findings: list[Finding]) -> None:
    """Catch cross-file step numbers that no longer exist in the target."""
    text = path.read_text(encoding="utf-8")
    if path.name == "SKILL.md":
        base = path.parent
    elif path.parent.name in ("playbooks", "references", "evals"):
        base = path.parent.parent
    else:
        base = path.parent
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


def check_inline_references(path: Path, root: Path, findings: list[Finding]) -> None:
    text = path.read_text(encoding="utf-8")
    if path.name == "SKILL.md":
        base = path.parent
    else:
        base = next(
            (ancestor for ancestor in path.parents if (ancestor / "SKILL.md").is_file()),
            path.parent.parent,
        )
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


def check_markdown_links(path: Path, root: Path, findings: list[Finding]) -> None:
    text = path.read_text(encoding="utf-8")
    for number, line in outside_code_lines(text):
        # Paths in inline code are usually examples or commands, not links to this repository.
        line = re.sub(r"`[^`]*`", "", line)
        for raw in LINK_RE.findall(line):
            target = clean_link_target(raw)
            if target and not (path.parent / target).exists():
                add(findings, "local-link", path, number, f"Missing local link target: {target}")


def check_budget(path: Path, policy: dict, findings: list[Finding]) -> None:
    if not path.exists():
        add(findings, "budget-file", path, 1, "Configured resident file does not exist")
        return
    text = path.read_text(encoding="utf-8")
    lines = len(text.splitlines())
    size = len(text.encode("utf-8"))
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
    result = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", base, "--"],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        add(findings, "mirror-change", Path("."), 1, f"Cannot compare against {base}: {result.stderr.strip()}")
        return
    changed = {relative for relative in result.stdout.split("\0") if relative}
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "-z", "--", "skills/oil-frontend", "skills/oil-ui"],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    if untracked.returncode == 0:
        changed.update(relative for relative in untracked.stdout.split("\0") if relative)
    for relative in sorted(changed):
        path = Path(relative)
        if path.parts[:2] == ("skills", "oil-frontend") or path.parts[:2] == ("skills", "oil-ui"):
            add(findings, "mirror-change", path, 1, "Upstream mirror changed outside the sync workflow")


def audit(root: Path, policy_path: Path, base: str | None = None) -> list[Finding]:
    root = root.resolve()
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    findings: list[Finding] = []
    skill_dirs = sorted(path for path in (root / "skills").iterdir() if path.is_dir())
    for directory in skill_dirs:
        path = directory / "SKILL.md"
        if not path.is_file():
            add(findings, "missing-entry", path, 1, "Skill directory must contain a top-level SKILL.md")
        else:
            check_frontmatter(path, root, findings)
        if not is_mirror(path, root):
            if path.is_file():
                if path == root / "skills" / "lora-mode" / "SKILL.md":
                    check_lora_mode_resolution(path, findings, root)
                    check_step_references(path, findings)
                check_inline_references(path, root, findings)
                check_markdown_links(path, root, findings)
            for resource in sorted(directory.glob("references/**/*.md")) + sorted(directory.glob("playbooks/**/*.md")):
                if directory == root / "skills" / "lora-mode":
                    check_lora_mode_resolution(resource, findings, root)
                    check_step_references(resource, findings)
                check_inline_references(resource, root, findings)
                check_markdown_links(resource, root, findings)
    for relative in policy.get("documentation", []):
        path = root / relative
        if not path.exists():
            add(findings, "missing-documentation", path, 1, "Configured documentation does not exist")
        elif not is_mirror(path, root):
            check_markdown_links(path, root, findings)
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
    parser.add_argument("--base", help="Reject manual changes to upstream mirrors since this Git base")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    policy = args.policy or Path(__file__).with_name("audit-policy.json")
    base = args.base
    if base is None:
        probe = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", "origin/main"],
            cwd=args.root,
            text=True,
            capture_output=True,
            check=False,
        )
        base = "origin/main" if probe.returncode == 0 else None
    findings = audit(args.root, policy, base)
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
