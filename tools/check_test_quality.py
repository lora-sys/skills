#!/usr/bin/env python3
"""Flag tests that read source files and assert string content.

Tests should exercise behavior through public interfaces. Reading repository
source and asserting substrings pins implementation details. The exception is
when the target itself is a generator, config, or text artifact; mark those
tests with `test-quality: allow <generator|config|text-artifact> - <reason>`.
Python tests use `#`, JS/TS tests use `//`.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BASELINE_VERSION = 1
BASELINE_TOOL = "check_test_quality"
PYTHON_SOURCE_ASSERTION_CODE = "python-source-string-assertion"
JS_SOURCE_ASSERTION_CODE = "js-source-string-assertion"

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

SOURCE_SUFFIXES = (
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
    ".astro",
    ".vue",
    ".svelte",
    ".go",
    ".rs",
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
    ".rb",
    ".php",
    ".sh",
    ".bash",
    ".zsh",
)

JS_SUFFIXES = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"}

MARKER_RE = re.compile(
    r"(?:#|//|/\*|\*)\s*test-quality:\s*allow\s+(generator|config|text-artifact)\s*[-:]\s*(\S.*)$"
)
ALLOW_KINDS = {"generator", "config", "text-artifact"}

ASSERT_METHODS = {
    "assertIn",
    "assertNotIn",
    "assertEqual",
    "assertNotEqual",
    "assertRegex",
    "assertNotRegex",
    "assertMultiLineEqual",
    "assertNotMultiLineEqual",
    "assertStartsWith",
    "assertEndsWith",
    "assertSequenceEqual",
    "assertListEqual",
    "assertTupleEqual",
    "assertSetEqual",
    "assertDictEqual",
}
REGEX_ASSERT_METHODS = {"assertRegex", "assertNotRegex"}
ASSERT_PASSTHROUGH = {"assertTrue", "assertFalse"}
CONTENT_METHODS = {
    "find",
    "rfind",
    "index",
    "rindex",
    "count",
    "startswith",
    "endswith",
    "match",
    "search",
    "fullmatch",
}
RE_METHODS = {"match", "search", "fullmatch", "findall", "finditer", "sub"}


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    message: str
    code: str
    source: str


@dataclass(frozen=True)
class BaselineEntry:
    fingerprint: str
    path: str
    code: str
    source: str
    count: int


class BaselineError(ValueError):
    pass


@dataclass(frozen=True)
class Marker:
    line: int
    kind: str
    reason: str


@dataclass
class Scope:
    paths: dict[str, str]
    handles: dict[str, str]
    reads: dict[str, str]

    def copy(self) -> "Scope":
        return Scope(dict(self.paths), dict(self.handles), dict(self.reads))


def _line_markers(lines: list[str]) -> list[Marker]:
    markers: list[Marker] = []
    for number, raw in enumerate(lines, 1):
        text = raw.rstrip()
        if text.rstrip().endswith("*/"):
            text = text.rstrip()[:-2]
        match = MARKER_RE.search(text)
        if not match:
            continue
        kind = match.group(1)
        reason = match.group(2).strip().rstrip("*/").strip()
        if kind in ALLOW_KINDS and reason:
            markers.append(Marker(number, kind, reason))
    return markers


def _is_source_path(value: str) -> bool:
    cleaned = value.strip().strip("'\"").split("?")[0].split("#")[0].rstrip("/")
    if not cleaned or any(character.isspace() for character in cleaned):
        return False
    lowered = cleaned.lower()
    return any(lowered.endswith(suffix) for suffix in SOURCE_SUFFIXES)


def _strip_query(value: str) -> str:
    return value.strip().strip("'\"").split("?")[0].split("#")[0]


def _str_constants(node: ast.AST) -> list[str]:
    return [
        n.value
        for n in ast.walk(node)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    ]


def _strip_await(node: ast.AST) -> ast.AST:
    while isinstance(node, ast.Await):
        node = node.value
    return node


def _path_label(node: ast.AST, scope: Scope) -> str | None:
    for value in _str_constants(node):
        if _is_source_path(value):
            return _strip_query(value)
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and child.id in scope.paths:
            return scope.paths[child.id]
    return None


def _open_label(node: ast.AST, scope: Scope) -> str | None:
    node = _strip_await(node)
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name) and func.id == "open":
        if node.args:
            return _path_label(node.args[0], scope)
        return None
    if isinstance(func, ast.Attribute) and func.attr == "open":
        return _path_label(func.value, scope)
    return None


def _handle_label(node: ast.AST, scope: Scope) -> str | None:
    node = _strip_await(node)
    if isinstance(node, ast.Name) and node.id in scope.handles:
        return scope.handles[node.id]
    return _open_label(node, scope)


def _read_label(node: ast.AST, scope: Scope) -> str | None:
    node = _strip_await(node)
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Attribute):
        attr = func.attr
        receiver = func.value
        if attr in {"read_text", "read_bytes"}:
            return _path_label(receiver, scope)
        if attr in {"read", "readline", "readlines"}:
            label = _handle_label(receiver, scope)
            if label:
                return label
            if isinstance(receiver, ast.Name):
                return None
            return _read_label(receiver, scope)
        if (
            isinstance(func.value, ast.Name)
            and func.value.id == "inspect"
            and attr in {"getsource", "getsourcelines"}
        ):
            return "inspect source"
    return None


def _scope_nodes(nodes: list[ast.stmt]):
    stack = list(nodes)
    while stack:
        node = stack.pop()
        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
        ):
            continue
        yield node
        stack.extend(ast.iter_child_nodes(node))


def _target_names(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, (ast.Tuple, ast.List)):
        names: list[str] = []
        for element in node.elts:
            names.extend(_target_names(element))
        return names
    return []


def _analyze_scope(nodes: list[ast.stmt], seed: Scope | None = None) -> Scope:
    scope = seed.copy() if seed else Scope({}, {}, {})
    scope_nodes = list(_scope_nodes(nodes))
    for _ in range(6):
        changed = False
        for node in scope_nodes:
            if isinstance(node, ast.Assign):
                value = node.value
                targets = [name for target in node.targets for name in _target_names(target)]
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                value = node.value
                targets = _target_names(node.target)
            elif isinstance(node, ast.NamedExpr):
                value = node.value
                targets = _target_names(node.target)
            else:
                targets = []
                value = None
            if targets and value is not None:
                read = _read_label(value, scope)
                opened = _open_label(value, scope)
                path = None if read or opened else _path_label(value, scope)
                for name in targets:
                    if read and scope.reads.get(name) != read:
                        scope.reads[name] = read
                        changed = True
                    if opened and scope.handles.get(name) != opened:
                        scope.handles[name] = opened
                        changed = True
                    if path and scope.paths.get(name) != path:
                        scope.paths[name] = path
                        changed = True
            if isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    if not isinstance(item.optional_vars, ast.Name):
                        continue
                    opened = _open_label(item.context_expr, scope)
                    if opened and scope.handles.get(item.optional_vars.id) != opened:
                        scope.handles[item.optional_vars.id] = opened
                        changed = True
        if not changed:
            break
    return scope


def _node_reads_source(node: ast.AST, scope: Scope) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and child.id in scope.reads:
            return True
        if isinstance(child, ast.Call) and _read_label(child, scope) is not None:
            return True
    return False


def _is_string_value(node: ast.AST) -> bool:
    node = _strip_await(node)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return True
    if isinstance(node, ast.JoinedStr):
        return any(
            isinstance(value, ast.Constant) and isinstance(value.value, str)
            for value in node.values
        )
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        return _is_string_value(node.left) or _is_string_value(node.right)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "format"
    ):
        return _is_string_value(node.func.value)
    return False


def _call_content_match(call: ast.Call, scope: Scope) -> bool:
    func = call.func
    if isinstance(func, ast.Attribute):
        name = func.attr
        if name in CONTENT_METHODS:
            if (
                call.args
                and any(_is_string_value(arg) for arg in call.args)
                and _node_reads_source(func.value, scope)
            ):
                return True
        if (
            isinstance(func.value, ast.Name)
            and func.value.id in {"re", "regex"}
            and name in RE_METHODS
            and any(_is_string_value(arg) for arg in call.args)
            and any(_node_reads_source(arg, scope) for arg in call.args)
        ):
            return True
    return False


def _call_assertion_match(call: ast.Call, scope: Scope) -> bool:
    func = call.func
    name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else None
    if name is None:
        return False
    if name in ASSERT_METHODS:
        values = call.args[:2]
        if name in REGEX_ASSERT_METHODS:
            return any(_node_reads_source(arg, scope) for arg in values)
        has_string = any(_is_string_value(arg) for arg in values)
        reads = any(_node_reads_source(arg, scope) for arg in values)
        return has_string and reads
    if name in ASSERT_PASSTHROUGH:
        return any(_expression_asserts(arg, scope) for arg in call.args[:1])
    return False


def _compare_match(node: ast.Compare, scope: Scope) -> bool:
    left = node.left
    for index, op in enumerate(node.ops):
        right = node.comparators[index]
        if isinstance(op, (ast.In, ast.NotIn, ast.Eq, ast.NotEq)):
            left_string = _is_string_value(left)
            right_string = _is_string_value(right)
            left_reads = _node_reads_source(left, scope)
            right_reads = _node_reads_source(right, scope)
            if (left_string and right_reads) or (right_string and left_reads):
                return True
        left = right
    return False


def _expression_asserts(expr: ast.AST, scope: Scope) -> bool:
    expr = _strip_await(expr)
    if isinstance(expr, ast.BoolOp):
        return any(_expression_asserts(value, scope) for value in expr.values)
    if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.Not):
        return _expression_asserts(expr.operand, scope)
    if isinstance(expr, ast.Compare) and _compare_match(expr, scope):
        return True
    if isinstance(expr, ast.Call) and _call_assertion_match(expr, scope):
        return True
    for child in ast.walk(expr):
        if isinstance(child, ast.Call) and _call_content_match(child, scope):
            return True
        if isinstance(child, ast.Compare) and _compare_match(child, scope):
            return True
    return False


def _is_assert_call(node: ast.Call) -> bool:
    func = node.func
    name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
    return name in ASSERT_METHODS or name in ASSERT_PASSTHROUGH


def _python_function_name_markers(func: ast.AST, markers: list[Marker], file_header_limit: int) -> list[Marker]:
    if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return []
    start = func.lineno
    if func.decorator_list:
        start = min(start, min(decorator.lineno for decorator in func.decorator_list))
    end = getattr(func, "end_lineno", func.lineno) or func.lineno
    allowed: list[Marker] = []
    for marker in markers:
        if marker.line <= file_header_limit or start <= marker.line <= end:
            allowed.append(marker)
    return allowed


def _normalize_source_line(line: str) -> str:
    return " ".join(line.split())


def _source_line(lines: list[str], line: int) -> str:
    if 1 <= line <= len(lines):
        return _normalize_source_line(lines[line - 1])
    return ""


def _audit_python(path: Path) -> list[Finding]:
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    lines = text.splitlines()
    markers = _line_markers(lines)
    scope_nodes = list(_scope_nodes(tree.body))
    module_scope = _analyze_scope(tree.body)
    first_def = min(
        (
            node.lineno
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        ),
        default=1,
    )
    header_limit = max(0, min(15, first_def - 1))
    header_markers = [m for m in markers if m.line <= header_limit]
    findings: list[Finding] = []
    seen: set[tuple[int, str]] = set()

    def record(line: int, message: str) -> None:
        key = (line, message)
        if key not in seen:
            seen.add(key)
            findings.append(
                Finding(
                    path,
                    line,
                    message,
                    PYTHON_SOURCE_ASSERTION_CODE,
                    _source_line(lines, line),
                )
            )

    def source_message(expr: ast.AST, scope: Scope) -> str:
        labels: set[str] = set()
        for child in ast.walk(expr):
            if isinstance(child, ast.Name) and child.id in scope.reads:
                labels.add(scope.reads[child.id])
            elif isinstance(child, ast.Call):
                label = _read_label(child, scope)
                if label:
                    labels.add(label)
        target = f" of source file '{sorted(labels)[0]}'" if labels else ""
        return (
            f"test reads source and asserts string content{target}; "
            "exercise behavior or add 'test-quality: allow <generator|config|text-artifact> - <reason>'"
        )

    def scan_nodes(nodes, scope: Scope, allowed_markers: list[Marker]) -> None:
        if allowed_markers:
            return
        for node in nodes:
            if isinstance(node, ast.Assert) and _expression_asserts(node.test, scope):
                record(node.lineno, source_message(node.test, scope))
            elif isinstance(node, ast.Call) and _is_assert_call(node) and _expression_asserts(node, scope):
                record(node.lineno, source_message(node, scope))

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            func_scope = _analyze_scope(node.body, seed=module_scope)
            allowed = header_markers + _python_function_name_markers(node, markers, header_limit)
            scan_nodes(list(_scope_nodes(node.body)), func_scope, allowed)
    module_nodes = [
        node
        for node in scope_nodes
        if isinstance(node, ast.Assert)
        or isinstance(node, ast.Call)
        and _is_assert_call(node)
    ]
    scan_nodes(module_nodes, module_scope, header_markers)
    return sorted(findings, key=lambda finding: finding.line)


JS_READ_RE = re.compile(
    r"\b(?:readFile|readFileSync|read_text|read_bytes|readTextFile|read_file)\b|"
    r"\bBun\.file\s*\(|\bDeno\.readTextFile\s*\("
)
JS_ASSIGN_RE = re.compile(r"(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(.+)$")
JS_HELPER_RE = re.compile(
    r"(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?"
    r"(?:\([^)]*\)|[A-Za-z_$][\w$]*)(?:\s*:\s*[\w<>\[\]| ,]+)?\s*=>\s*(.+)$"
)
JS_TEST_START_RE = re.compile(r"^\s*(?:test|it)\s*\(")
JS_STRING_RE = re.compile(r"(['\"`])((?:\\.|(?!\1)[^\\])*?)\1")


def _js_source_literal(text: str) -> str | None:
    for match in JS_STRING_RE.finditer(text):
        value = match.group(2)
        if _is_source_path(value):
            return _strip_query(value)
    return None


def _js_has_assert(text: str) -> bool:
    return bool(re.search(r"\bassert\s*[.(]|\bexpect\s*\(", text))


def _js_asserts_string(text: str, names: list[str] | None = None) -> bool:
    names = names or []
    if re.search(r"\bassert\.(?:match|doesNotMatch)\s*\(", text):
        return True
    content = (
        "includes(",
        "match(",
        "startsWith(",
        "endsWith(",
        "indexOf(",
        ".test(",
    )
    if any(token in text for token in content):
        return True
    if re.search(r"\.to(?:Contain|Match)\s*\(", text):
        return True
    if not names:
        return False
    if re.search(r"\.to(?:Equal|Be|StrictEqual)\(\s*['\"`]", text):
        return True
    alternatives = "|".join(
        re.escape(name) for name in sorted(set(names), key=len, reverse=True)
    )
    subject = (
        rf"(?:{alternatives})"
        rf"(?:(?:\.[A-Za-z_$][\w$]*\([^()]*\))|\[[^\]]+\])*"
    )
    equality = (
        r"\bassert\.(?:strictEqual|notStrictEqual|equal|notEqual|"
        r"deepEqual|deepStrictEqual)\s*\("
    )
    forward = rf"{equality}\s*{subject}\s*,\s*['\"`/]"
    reverse = rf"{equality}\s*['\"`/][^,]*\s*,\s*{subject}\s*[,)]"
    return bool(re.search(forward, text) or re.search(reverse, text))


def _audit_js(path: Path) -> list[Finding]:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    markers = _line_markers(lines)
    test_starts = [i for i, line in enumerate(lines, 1) if JS_TEST_START_RE.match(line)]
    first_test = test_starts[0] if test_starts else None

    def is_exempt(line_number: int) -> bool:
        previous = [start for start in test_starts if start <= line_number]
        current = previous[-1] if previous else None
        for marker in markers:
            if first_test is not None and marker.line < first_test:
                return True
            if first_test is None and marker.line <= 15:
                return True
            if current is not None and current - 3 <= marker.line <= line_number:
                return True
        return False

    helpers: set[str] = set()
    for line in lines:
        helper = JS_HELPER_RE.search(line)
        if helper and JS_READ_RE.search(helper.group(2)):
            helpers.add(helper.group(1))

    def has_read_indicator(text_line: str) -> bool:
        if JS_READ_RE.search(text_line):
            return True
        return any(re.search(rf"\b{re.escape(helper)}\s*\(", text_line) for helper in helpers)

    path_vars: dict[str, str] = {}
    read_vars: dict[str, str] = {}
    read_lines: set[int] = set()
    module_path_vars: dict[str, str] = {}
    module_read_vars: dict[str, str] = {}
    read_vars_at_line: dict[int, dict[str, str]] = {}
    for number, line in enumerate(lines, 1):
        if number in test_starts and number != first_test:
            path_vars = dict(module_path_vars)
            read_vars = dict(module_read_vars)
            read_lines = set()
        if not line.lstrip().startswith(("//", "*", "/*")):
            assignment = JS_ASSIGN_RE.search(line)
            if assignment:
                name = assignment.group(1)
                rhs = assignment.group(2)
                literal = _js_source_literal(rhs)
                referenced_path = None
                for known, label in path_vars.items():
                    if re.search(rf"\b{re.escape(known)}\b", rhs):
                        referenced_path = label
                        break
                if has_read_indicator(rhs) and (literal or referenced_path):
                    read_vars[name] = literal or referenced_path or "source file"
                    read_lines.add(number)
                elif literal and not has_read_indicator(rhs):
                    path_vars[name] = literal
        if first_test is None or number < first_test:
            module_path_vars = dict(path_vars)
            module_read_vars = dict(read_vars)
        read_vars_at_line[number] = dict(read_vars)

    findings: list[Finding] = []
    seen: set[tuple[int, str]] = set()

    def record(line: int, message: str) -> None:
        key = (line, message)
        if key not in seen:
            seen.add(key)
            findings.append(
                Finding(
                    path,
                    line,
                    message,
                    JS_SOURCE_ASSERTION_CODE,
                    _source_line(lines, line),
                )
            )

    for number, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if stripped.startswith(("//", "*", "/*")) or number in read_lines:
            continue
        if not _js_has_assert(line):
            continue
        referenced = [
            (name, label)
            for name, label in read_vars_at_line.get(number, {}).items()
            if re.search(rf"\b{re.escape(name)}\b", line)
        ]
        if referenced:
            if not _js_asserts_string(line, [name for name, _ in referenced]) or is_exempt(number):
                continue
            name, label = referenced[0]
            record(
                number,
                f"test asserts string content of source file '{label}' via '{name}'; "
                "assert observable behavior or add 'test-quality: allow <generator|config|text-artifact> - <reason>'",
            )
        elif (
            has_read_indicator(line)
            and _js_source_literal(line)
            and not is_exempt(number)
            and _js_asserts_string(line)
        ):
            label = _js_source_literal(line) or "source file"
            record(
                number,
                f"test asserts string content of source file '{label}'; "
                "assert observable behavior or add 'test-quality: allow <generator|config|text-artifact> - <reason>'",
            )
    return findings


def _looks_like_python_test(path: Path) -> bool:
    return path.suffix == ".py" and (
        path.name.startswith("test_") or path.name.endswith("_test.py")
    )


def _looks_like_js_test(path: Path) -> bool:
    return path.suffix in JS_SUFFIXES and bool(
        re.search(r"\.(?:test|spec)\.[cm]?[jt]sx?$", path.name)
    )


def _iter_test_files(paths: list[Path]):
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
            if _looks_like_python_test(child) or _looks_like_js_test(child):
                yield child


def audit(paths: list[Path]) -> list[Finding]:
    findings: list[Finding] = []
    for path in _iter_test_files(paths):
        if path.suffix == ".py":
            findings.extend(_audit_python(path))
        elif _looks_like_js_test(path):
            findings.extend(_audit_js(path))
    findings.sort(key=lambda finding: (str(finding.path), finding.line, finding.message))
    return findings


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _git_root(path: Path) -> Path | None:
    probe = path if path.is_dir() else path.parent
    try:
        result = subprocess.run(
            ["git", "-C", str(probe), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return Path(result.stdout.strip()).resolve()


def _fingerprint_root(paths: list[Path]) -> Path:
    resolved = [path.resolve() for path in paths]
    git_roots = {_git_root(path) for path in resolved}
    if len(git_roots) == 1:
        root = next(iter(git_roots))
        if root is not None:
            return root
    cwd = Path.cwd().resolve()
    if all(_is_relative_to(path, cwd) for path in resolved):
        return cwd
    dirs = [path if path.is_dir() else path.parent for path in resolved]
    try:
        return Path(os.path.commonpath([str(directory) for directory in dirs]))
    except ValueError:
        return cwd


def _relative_path(path: Path, root: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return Path(os.path.relpath(resolved, root)).as_posix()


def _fingerprint(relative_path: str, code: str, source: str) -> str:
    payload = "\0".join((relative_path, code, source))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _finding_fingerprint(finding: Finding, root: Path) -> str:
    return _fingerprint(_relative_path(finding.path, root), finding.code, finding.source)


def _baseline_entries(findings: list[Finding], root: Path) -> list[BaselineEntry]:
    counts: dict[tuple[str, str, str], int] = {}
    for finding in findings:
        key = (_relative_path(finding.path, root), finding.code, finding.source)
        counts[key] = counts.get(key, 0) + 1
    entries = [
        BaselineEntry(_fingerprint(path, code, source), path, code, source, count)
        for (path, code, source), count in counts.items()
    ]
    entries.sort(key=lambda entry: (entry.path, entry.code, entry.source, entry.fingerprint))
    return entries


def _write_baseline(path: Path, entries: list[BaselineEntry]) -> None:
    payload = {
        "version": BASELINE_VERSION,
        "tool": BASELINE_TOOL,
        "findings": [
            {
                "fingerprint": entry.fingerprint,
                "path": entry.path,
                "code": entry.code,
                "source": entry.source,
                "count": entry.count,
            }
            for entry in entries
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _require_string(item: dict, key: str, index: int, path: Path) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value:
        raise BaselineError(
            f"malformed baseline {path}: findings[{index}].{key} must be a non-empty string"
        )
    return value


def _load_baseline(path: Path) -> list[BaselineEntry]:
    if not path.exists():
        raise BaselineError(f"baseline not found: {path}")
    if not path.is_file():
        raise BaselineError(f"baseline is not a file: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise BaselineError(f"malformed baseline {path}: invalid JSON: {error}") from error
    except (OSError, UnicodeDecodeError) as error:
        raise BaselineError(f"cannot read baseline {path}: {error}") from error
    if not isinstance(raw, dict):
        raise BaselineError(f"malformed baseline {path}: top-level value must be an object")
    if raw.get("tool") != BASELINE_TOOL:
        raise BaselineError(f"malformed baseline {path}: tool must be '{BASELINE_TOOL}'")
    version = raw.get("version")
    if type(version) is not int or version != BASELINE_VERSION:
        raise BaselineError(
            f"malformed baseline {path}: unsupported version {version!r}; expected {BASELINE_VERSION}"
        )
    raw_findings = raw.get("findings")
    if not isinstance(raw_findings, list):
        raise BaselineError(f"malformed baseline {path}: findings must be a list")
    entries: list[BaselineEntry] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_findings):
        if not isinstance(item, dict):
            raise BaselineError(f"malformed baseline {path}: findings[{index}] must be an object")
        fingerprint = _require_string(item, "fingerprint", index, path)
        relative = _require_string(item, "path", index, path)
        code = _require_string(item, "code", index, path)
        source = item.get("source")
        if not isinstance(source, str):
            raise BaselineError(
                f"malformed baseline {path}: findings[{index}].source must be a string"
            )
        count = item.get("count")
        if type(count) is not int or count < 1:
            raise BaselineError(
                f"malformed baseline {path}: findings[{index}].count must be a positive integer"
            )
        if Path(relative).is_absolute():
            raise BaselineError(
                f"malformed baseline {path}: findings[{index}].path must be repo-relative"
            )
        expected = _fingerprint(relative, code, source)
        if fingerprint != expected:
            raise BaselineError(
                f"malformed baseline {path}: findings[{index}].fingerprint does not match "
                "path, code, and source"
            )
        if fingerprint in seen:
            raise BaselineError(f"malformed baseline {path}: duplicate fingerprint {fingerprint}")
        seen.add(fingerprint)
        entries.append(BaselineEntry(fingerprint, relative, code, source, count))
    return entries


def _compare_with_baseline(
    findings: list[Finding], entries: list[BaselineEntry], root: Path
) -> tuple[list[Finding], list[tuple[BaselineEntry, int]], int]:
    remaining = {entry.fingerprint: entry.count for entry in entries}
    new_findings: list[Finding] = []
    unchanged = 0
    for finding in findings:
        fingerprint = _finding_fingerprint(finding, root)
        if remaining.get(fingerprint, 0) > 0:
            remaining[fingerprint] -= 1
            unchanged += 1
        else:
            new_findings.append(finding)
    resolved = [
        (entry, remaining[entry.fingerprint])
        for entry in entries
        if remaining.get(entry.fingerprint, 0) > 0
    ]
    return new_findings, resolved, unchanged


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument(
        "--write-baseline",
        type=Path,
        metavar="PATH",
        help="write current findings as a versioned baseline and exit 0",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        metavar="PATH",
        help="compare with a baseline; fail only on new findings",
    )
    args = parser.parse_args(argv)
    if args.write_baseline and args.baseline:
        print("--write-baseline cannot be combined with --baseline", file=sys.stderr)
        return 2
    paths = args.paths or [ROOT]
    for path in paths:
        if not path.exists():
            print(f"{path}: path not found", file=sys.stderr)
            return 2
    root = _fingerprint_root(paths)
    findings = audit(paths)
    if args.write_baseline:
        entries = _baseline_entries(findings, root)
        _write_baseline(args.write_baseline, entries)
        noun = "entry" if len(entries) == 1 else "entries"
        print(
            f"wrote {len(entries)} baseline {noun} from "
            f"{len(findings)} test-quality finding(s) to {args.write_baseline}"
        )
        return 0
    if args.baseline:
        try:
            entries = _load_baseline(args.baseline)
        except BaselineError as error:
            print(error, file=sys.stderr)
            return 2
        new_findings, resolved, unchanged = _compare_with_baseline(findings, entries, root)
        for finding in new_findings:
            print(f"{finding.path}:{finding.line}: test-quality: {finding.message} [new]")
        for entry, count in resolved:
            suffix = f" (x{count})" if count > 1 else ""
            print(f"baseline resolved: {entry.path}: {entry.code}: {entry.source}{suffix}")
        resolved_total = sum(count for _, count in resolved)
        print(
            f"{len(new_findings)} new test-quality finding(s), "
            f"{resolved_total} resolved, {unchanged} unchanged"
        )
        return 1 if new_findings else 0
    for finding in findings:
        print(f"{finding.path}:{finding.line}: test-quality: {finding.message}")
    if findings:
        print(f"{len(findings)} test-quality finding(s)")
        return 1
    print("0 test-quality findings")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
