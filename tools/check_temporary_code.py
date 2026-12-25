#!/usr/bin/env python3
"""Check temporary-code metadata and unannotated debug, compat, flag, and script code.

Temporary code must carry one comment line:

    TEMP(<kind>) issue=<issue-ref>; expires=<YYYY-MM-DD>; delete-when=<condition>

Kinds: debug-output, compat-layer, feature-flag, one-off-script. Missing or
malformed fields and expired dates fail. Obvious debug statements, compatibility
layers, feature flags, and one-off scripts without a matching annotation also fail.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

IGNORED_PARTS = {
    ".git",
    ".hg",
    ".svn",
    ".agents",
    ".claude",
    ".codex",
    ".qoder-cn",
    "node_modules",
    "vendor",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
    ".astro",
    "coverage",
}

CODE_SUFFIXES = {
    ".py",
    ".pyi",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".mts",
    ".cts",
    ".go",
    ".rs",
    ".rb",
    ".java",
    ".kt",
    ".kts",
    ".swift",
    ".c",
    ".h",
    ".cc",
    ".cpp",
    ".hpp",
    ".cs",
    ".php",
    ".pl",
    ".ps1",
    ".sh",
    ".bash",
    ".zsh",
}

KINDS = {"debug-output", "compat-layer", "feature-flag", "one-off-script"}
REQUIRED_KEYS = {"issue", "expires", "delete-when"}

MARKER_RE = re.compile(
    r"(?:#|//|/\*|\*|--|;)\s*TEMP\((?P<kind>[^)]*)\)(?P<rest>.*)$"
)
ISSUE_RE = re.compile(
    r"^(?:#\d+|https?://\S+|[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#\d+|[A-Z][A-Z0-9]+-\d+)$"
)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

DEBUG_PATTERNS = (
    re.compile(r"\bbreakpoint\s*\("),
    re.compile(r"\bpdb\.set_trace\s*\("),
    re.compile(r"\bconsole\.debug\s*\("),
    re.compile(r"\bprint\s*\([^\n]*['\"](?:DEBUG|debug)\b"),
    re.compile(r"\bconsole\.(?:log|debug)\s*\([^\n]*['\"][^'\"]*\b(?:DEBUG|debug)\b"),
)
JS_DEBUGGER_RE = re.compile(r"^\s*debugger\s*;?\s*(?://.*)?$")

COMPAT_COMMENT_RE = re.compile(
    r"(?i)^(?:#|//|/\*|\*|--)\s*(?:compat\s*:|backwards?[- ]compat(?:ibility)?\s*:|"
    r"compat(?:ibility)?\s+(?:layer|shim)\s*:|legacy\s+shim\s*:)"
)
COMPAT_DECL_RE = re.compile(
    r"\b(?:def|class|function|func|fn|const|let|var|type|interface|struct)\s+([A-Za-z_$][\w$]*)"
)
LEGACY_NAME_PARTS = {"compat", "compatibility", "shim", "shims"}

FLAG_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:[A-Z][A-Z0-9_]*FEATURE[A-Z0-9_]*|FEATURE_[A-Z0-9_]+)(?![A-Za-z0-9_])"
)
FLAG_WORD_RE = re.compile(r"(?i)\bfeature_?flags?\w*\b")

ONEOFF_SCRIPT_RE = re.compile(
    r"^(?:tmp|temp|scratch|oneoff|one-off|adhoc|ad-hoc)[_-].*$"
)


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    code: str
    message: str


@dataclass(frozen=True)
class Marker:
    line: int
    kind: str
    valid: bool


def _strip_trailing_comment_end(text: str) -> str:
    stripped = text.rstrip()
    if stripped.endswith("*/"):
        return stripped[:-2].strip()
    return stripped


def _parse_marker(line_text: str, line_number: int) -> tuple[Marker | None, list[str], dt.date | None]:
    match = MARKER_RE.search(line_text)
    if not match:
        return None, [], None
    kind = match.group("kind").strip()
    rest = _strip_trailing_comment_end(match.group("rest"))
    errors: list[str] = []
    if kind not in KINDS:
        errors.append(f"unknown kind {kind!r}")
    attributes: dict[str, str] = {}
    if rest:
        for part in rest.split(";"):
            part = part.strip()
            if not part:
                continue
            if "=" not in part:
                errors.append(f"malformed field {part!r}")
                continue
            key, value = part.split("=", 1)
            key = key.strip()
            value = value.strip()
            if key in attributes:
                errors.append(f"duplicate field {key!r}")
                continue
            attributes[key] = value
    for key in sorted(REQUIRED_KEYS):
        if not attributes.get(key):
            errors.append(f"missing {key}")
    for key in sorted(set(attributes) - REQUIRED_KEYS):
        errors.append(f"unknown field {key!r}")
    issue = attributes.get("issue")
    if issue and not ISSUE_RE.match(issue):
        errors.append(f"invalid issue {issue!r}")
    expires_value = attributes.get("expires")
    expires: dt.date | None = None
    if expires_value:
        if not DATE_RE.match(expires_value):
            errors.append(f"invalid expires {expires_value!r}")
        else:
            try:
                expires = dt.date.fromisoformat(expires_value)
            except ValueError:
                errors.append(f"invalid expires {expires_value!r}")
    marker = Marker(line=line_number, kind=kind, valid=not errors)
    return marker, errors, expires


def _identifier_has_legacy_segment(name: str) -> bool:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    parts = [part.lower() for part in spaced.split("_") if part]
    return any(part in LEGACY_NAME_PARTS for part in parts)


def _comment_only(stripped: str) -> bool:
    return stripped.startswith(("#", "//", "/*", "*", "--", ";"))


def _is_test_path(path: Path) -> bool:
    name = path.name.lower()
    if name.startswith("test_") or name.endswith("_test.py"):
        return True
    if re.search(r"\.(?:test|spec)\.", name):
        return True
    return any(
        part.lower() in {"test", "tests", "__tests__", "fixture", "fixtures"}
        for part in path.parts[:-1]
    )


def _line_marked(line_number: int, kind: str, markers_by_line: dict[int, list[Marker]]) -> bool:
    for candidate_line in (line_number, line_number - 1):
        if any(marker.kind == kind for marker in markers_by_line.get(candidate_line, [])):
            return True
    return False


def _audit_file(path: Path, today: dt.date) -> list[Finding]:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    findings: list[Finding] = []
    markers_by_line: dict[int, list[Marker]] = {}
    is_test = _is_test_path(path)

    for number, line in enumerate(lines, 1):
        marker, errors, expires = _parse_marker(line, number)
        if marker is None:
            continue
        markers_by_line.setdefault(number, []).append(marker)
        if errors:
            findings.append(
                Finding(
                    path,
                    number,
                    "temp-invalid",
                    "invalid TEMP annotation: " + "; ".join(errors),
                )
            )
        if expires is not None and expires < today:
            findings.append(
                Finding(
                    path,
                    number,
                    "temp-expired",
                    f"TEMP annotation expired on {expires.isoformat()}",
                )
            )

    if ONEOFF_SCRIPT_RE.match(path.name) and path.suffix.lower() in CODE_SUFFIXES:
        header = [
            marker
            for line_number in range(1, min(len(lines), 10) + 1)
            for marker in markers_by_line.get(line_number, [])
        ]
        if not any(marker.kind == "one-off-script" for marker in header):
            findings.append(
                Finding(
                    path,
                    1,
                    "one-off-script",
                    "one-off script lacks TEMP(one-off-script) header metadata "
                    "with issue, expires, and delete-when",
                )
            )

    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped:
            continue
        comment_only = _comment_only(stripped)

        if not comment_only:
            if not _line_marked(number, "debug-output", markers_by_line):
                is_debug = any(pattern.search(line) for pattern in DEBUG_PATTERNS) or bool(
                    JS_DEBUGGER_RE.match(line)
                )
                if is_debug:
                    findings.append(
                        Finding(
                            path,
                            number,
                            "debug-output",
                            "unannotated debug output; remove it or add "
                            "TEMP(debug-output) issue=...; expires=...; delete-when=...",
                        )
                    )

            if not is_test and not _line_marked(number, "feature-flag", markers_by_line):
                if FLAG_TOKEN_RE.search(line) or FLAG_WORD_RE.search(line):
                    findings.append(
                        Finding(
                            path,
                            number,
                            "feature-flag",
                            "unannotated feature flag; remove it or add "
                            "TEMP(feature-flag) issue=...; expires=...; delete-when=...",
                        )
                    )

        if not is_test and not _line_marked(number, "compat-layer", markers_by_line):
            is_compat = False
            if comment_only and COMPAT_COMMENT_RE.search(stripped):
                is_compat = True
            elif not comment_only:
                for match in COMPAT_DECL_RE.finditer(line):
                    if _identifier_has_legacy_segment(match.group(1)):
                        is_compat = True
                        break
            if is_compat:
                findings.append(
                    Finding(
                        path,
                        number,
                        "compat-layer",
                        "unannotated compatibility layer; delete it or add "
                        "TEMP(compat-layer) issue=...; expires=...; delete-when=...",
                    )
                )

    return findings


def _iter_code_files(paths: list[Path]):
    for path in paths:
        if path.is_file():
            yield path
            continue
        if not path.is_dir():
            continue
        for child in sorted(path.rglob("*")):
            if not child.is_file():
                continue
            if any(part in IGNORED_PARTS for part in child.parts):
                continue
            if child.suffix.lower() in CODE_SUFFIXES:
                yield child


def audit(paths: list[Path], today: dt.date | None = None) -> list[Finding]:
    today = today or dt.date.today()
    findings: list[Finding] = []
    for path in _iter_code_files(paths):
        if path.suffix.lower() not in CODE_SUFFIXES:
            continue
        findings.extend(_audit_file(path, today))
    findings.sort(key=lambda finding: (str(finding.path), finding.line, finding.code, finding.message))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--today", type=dt.date.fromisoformat, default=None)
    args = parser.parse_args(argv)
    paths = args.paths or [ROOT]
    for path in paths:
        if not path.exists():
            print(f"{path}: path not found", file=sys.stderr)
            return 2
    findings = audit(paths, today=args.today)
    for finding in findings:
        print(f"{finding.path}:{finding.line}: {finding.code}: {finding.message}")
    if findings:
        print(f"{len(findings)} temporary-code finding(s)")
        return 1
    print("0 temporary-code findings")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
