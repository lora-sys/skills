#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import fnmatch
import io
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fact_gate import compare as compare_facts

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = next(
    (parent for parent in (Path.cwd(), SKILL_DIR, *SKILL_DIR.parents) if (parent / ".git").exists() or (parent / "documentation-manifest.json").exists()),
    SKILL_DIR.parents[1],
)
CONTRACTS_PATH = SKILL_DIR / "references" / "contracts.json"
MANIFEST_PATH = REPO_ROOT / "documentation-manifest.json"
CONFIG_PATH = REPO_ROOT / ".doc-guard.json"
PROSE_SCRIPT = SKILL_DIR / "scripts" / "prose_lint.mjs"
DOC_STUDIO_DIR = SKILL_DIR.parent / "doc-studio"
AUDIT_SCRIPT = DOC_STUDIO_DIR / "scripts" / "audit.py"
ARTICLE_SCRIPT = DOC_STUDIO_DIR / "scripts" / "check-articles.mjs"
COPY_CATALOG_PATH = DOC_STUDIO_DIR / "assets" / "banned-expressions.json"
PROFILES_PATH = SKILL_DIR / "assets" / "ai-style" / "profiles.json"
COPY_CATALOG: dict[str, dict[str, str]] | None = None
FRONTMATTER_MAX_LINES = 60
FRONTMATTER_MAX_KEYS = 64
FRONTMATTER_KEYS = {
    "aliases",
    "allowed-tools",
    "author",
    "authors",
    "compatibility",
    "date",
    "depends_on",
    "description",
    "disable-model-invocation",
    "doc_type",
    "draft",
    "id",
    "license",
    "metadata",
    "name",
    "owner",
    "parent_id",
    "paths",
    "references",
    "slug",
    "source_id",
    "status",
    "supersedes",
    "tags",
    "title",
}
DOC_EXTENSIONS = {".md", ".txt", ".json", ".csv", ""}
MARKDOWN_EXTENSIONS = {".md", ".txt", ""}
SEVERITY_RANK = {"suggestion": 0, "warning": 1, "error": 2}
NON_PROSE_KEYS = {
    "$id",
    "$schema",
    "id",
    "schema_version",
    "parser_version",
    "version",
    "commit",
    "sha",
    "url",
    "source",
    "path",
    "file",
    "evidence",
}
VALID_STATUSES = {"draft", "active", "deprecated", "archived"}


@dataclass
class Finding:
    path: str
    rule: str
    severity: str
    message: str
    line: int | None = None
    column: int | None = None
    location: str = ""
    suggestion: str = ""
    tool: str = "doc-guard"
    evidence: str = ""
    reason: str = ""
    file_lines: int | None = None
    source_line: str = ""
    range_unit: str = ""
    profile: str = ""
    rules_version: str = ""


def add(
    findings: list[Finding],
    path: Path,
    rule: str,
    severity: str,
    message: str,
    *,
    line: int | None = None,
    column: int | None = None,
    location: str = "",
    suggestion: str = "",
    tool: str = "doc-guard",
    evidence: str = "",
    reason: str = "",
    file_lines: int | None = None,
    source_line: str = "",
    range_unit: str = "",
    profile: str = "",
    rules_version: str = "",
) -> None:
    findings.append(
        Finding(
            path=str(path),
            rule=rule,
            severity=severity,
            message=message,
            line=line,
            column=column,
            location=location,
            suggestion=suggestion,
            tool=tool,
            evidence=evidence,
            reason=reason,
            file_lines=file_lines,
            source_line=source_line,
            range_unit=range_unit,
            profile=profile,
            rules_version=rules_version,
        )
    )


def read_text(path: Path, findings: list[Finding]) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        add(findings, path, "encoding.utf8", "error", f"File is not valid UTF-8: {exc}")
        return None


def split_frontmatter(text: str) -> tuple[dict[str, str], str, str]:
    if not text.startswith("---\n"):
        return {}, text, ""
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text, ""
    lines = text[4:end].splitlines()
    if len(lines) > FRONTMATTER_MAX_LINES:
        return {}, text, ""
    values: dict[str, str] = {}
    current_key = ""
    current_value = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[:1].isspace():
            if current_key == "metadata" or current_value in {"|", "|-", "|+", ">", ">-", ">+"}:
                continue
            return {}, text, ""
        if ":" not in line:
            return {}, text, ""
        key, value = line.split(":", 1)
        key = key.strip()
        if key not in FRONTMATTER_KEYS or key in values:
            return {}, text, ""
        value = value.strip()
        current_key, current_value = key, value
        if value.startswith("[") and value.endswith("]"):
            values[key] = ", ".join(item.strip().strip("\"'") for item in value[1:-1].split(",") if item.strip())
            continue
        if not value:
            items: list[str] = []
            while index < len(lines) and re.match(r"^\s+-\s+", lines[index]):
                items.append(lines[index].split("-", 1)[1].strip().strip("\"'"))
                index += 1
            if items:
                values[key] = ", ".join(items)
                continue
        values[key] = value.strip("\"'")
    if not values or len(values) > FRONTMATTER_MAX_KEYS:
        return {}, text, ""
    return values, text[end + 5 :], text[: end + 5]


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    values, body, _ = split_frontmatter(text)
    return values, body


def select_contract(path: Path, text: str, contracts: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rel = path.relative_to(REPO_ROOT).as_posix() if path.is_relative_to(REPO_ROOT) else path.name
    frontmatter, _ = parse_frontmatter(text) if path.suffix.lower() == ".md" else ({}, text)

    def merged(type_name: str) -> dict[str, Any]:
        contract = contracts["types"].get(type_name, {})
        format_name = contract.get("format", type_name)
        return {**contracts["formats"].get(format_name, {}), **contract}

    declared = frontmatter.get("doc_type")
    if declared:
        if declared not in contracts["types"]:
            return "unknown", {}
        return declared, merged(declared)
    for item in contracts["path_patterns"]:
        if fnmatch.fnmatch(rel, item["pattern"]):
            return item["type"], merged(item["type"])
    for name, contract in contracts["formats"].items():
        if path.suffix.lower() in contract["extensions"]:
            return name, merged(name)
    return "unknown", {}


def relative_path(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix() if path.is_relative_to(REPO_ROOT) else path.name


def display_path(path: Path) -> str:
    root = REPO_ROOT.resolve()
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)


def resolve_display_path(value: str) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (REPO_ROOT / path).resolve()


def load_manifest(findings: list[Finding]) -> dict[str, Any] | None:
    if not MANIFEST_PATH.exists():
        return None
    text = read_text(MANIFEST_PATH, findings)
    if text is None:
        return None
    try:
        manifest = json.loads(text)
    except json.JSONDecodeError as exc:
        add(findings, MANIFEST_PATH, "manifest.parse", "error", exc.msg, line=exc.lineno, column=exc.colno)
        return None
    try:
        import jsonschema
    except ImportError:
        add(findings, MANIFEST_PATH, "dependency.jsonschema", "error", "jsonschema is required for manifest validation")
        return manifest
    schema = json.loads((SKILL_DIR / "schemas" / "documentation-manifest.schema.json").read_text(encoding="utf-8"))
    for error in jsonschema.Draft202012Validator(schema).iter_errors(manifest):
        add(findings, MANIFEST_PATH, "manifest.schema", "error", error.message)
    return manifest


def load_profiles() -> dict[str, Any]:
    return json.loads(PROFILES_PATH.read_text(encoding="utf-8"))


def copy_catalog() -> dict[str, dict[str, str]]:
    global COPY_CATALOG
    if COPY_CATALOG is None:
        COPY_CATALOG = {}
        if COPY_CATALOG_PATH.exists():
            payload = json.loads(COPY_CATALOG_PATH.read_text(encoding="utf-8"))
            for items in payload.get("languages", {}).values():
                for item in items:
                    COPY_CATALOG[item["id"]] = item
    return COPY_CATALOG


def load_allowed_terms(cli_terms: Iterable[str], findings: list[Finding]) -> list[str]:
    terms: list[str] = []
    if CONFIG_PATH.exists():
        text = read_text(CONFIG_PATH, findings)
        if text is not None:
            try:
                config = json.loads(text)
            except json.JSONDecodeError as exc:
                add(findings, CONFIG_PATH, "config.allowlist", "error", f"Invalid .doc-guard.json: {exc.msg}", line=exc.lineno, column=exc.colno)
            else:
                configured = config.get("allowed_terms", []) if isinstance(config, dict) else None
                if not isinstance(configured, list) or any(not isinstance(term, str) or not term.strip() for term in configured):
                    add(findings, CONFIG_PATH, "config.allowlist", "error", ".doc-guard.json allowed_terms must be a list of non-empty strings")
                else:
                    terms.extend(term.strip() for term in configured)
    terms.extend(term.strip() for term in cli_terms)
    return list(dict.fromkeys(term for term in terms if term))


def directory_policy(path: Path, manifest: dict[str, Any] | None) -> dict[str, Any]:
    if not manifest:
        return {}
    rel = relative_path(path)
    parent = rel.rsplit("/", 1)[0] if "/" in rel else ""
    matches = []
    for item in manifest["directories"]:
        pattern = item["path"]
        if fnmatch.fnmatch(parent, pattern) or parent == pattern or parent.startswith(pattern + "/"):
            matches.append((len(pattern), item["policy"]))
    if not matches:
        return manifest["defaults"]
    return {**manifest["defaults"], **max(matches, key=lambda item: item[0])[1]}


def check_directory_policy(path: Path, contract_type: str, contract: dict[str, Any], text: str, manifest: dict[str, Any] | None, findings: list[Finding]) -> None:
    policy = directory_policy(path, manifest)
    if not policy:
        return
    suffix = path.suffix.lower().lstrip(".") or "none"
    allowed_formats = set(policy.get("allowed_formats", []))
    if allowed_formats and suffix not in allowed_formats:
        add(findings, path, "manifest.format", "error", f"Format {suffix or 'none'} is not allowed by the directory manifest")
    allowed_types = set(policy.get("allowed_types", []))
    if allowed_types and contract_type not in allowed_types:
        add(findings, path, "manifest.type", "error", f"Document type {contract_type} is not allowed by the directory manifest")
    if policy.get("require_owner"):
        frontmatter, _ = parse_frontmatter(text) if suffix in {"md", "txt", "none"} else ({}, text)
        owner = frontmatter.get("owner")
        if suffix == "json":
            try:
                owner = json.loads(text).get("owner")
            except json.JSONDecodeError:
                owner = None
        if not owner:
            add(findings, path, "manifest.owner", "error", "Directory manifest requires an owner")


def document_ids(path: Path, text: str) -> list[str]:
    if path.suffix.lower() in MARKDOWN_EXTENSIONS:
        frontmatter, _ = parse_frontmatter(text)
        identifier = frontmatter.get("id", "")
        return [identifier] if identifier else []
    if path.suffix.lower() == ".json":
        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            return []
        if not isinstance(value, dict):
            return []
        identifier = value.get("id") or value.get("$id")
        return [str(identifier)] if identifier else []
    if path.suffix.lower() == ".csv":
        try:
            rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
        except csv.Error:
            return []
        if rows and "id" in rows[0]:
            index = rows[0].index("id")
            return [row[index] for row in rows[1:] if index < len(row) and row[index]]
    return []


def document_id(path: Path, text: str) -> str:
    identifiers = document_ids(path, text)
    return identifiers[0] if identifiers else ""


def split_references(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in re.split(r"[,;]", value) if item.strip()]
    return []


def document_references(path: Path, text: str) -> list[str]:
    refs: list[str] = []
    if path.suffix.lower() in MARKDOWN_EXTENSIONS:
        frontmatter, body = parse_frontmatter(text)
        for key in ("depends_on", "references", "supersedes", "source_id", "parent_id"):
            refs.extend(split_references(frontmatter.get(key, "")))
        refs.extend(re.findall(r"\[\[([^\[\]]+)\]\]", markdown_prose(body)))
    elif path.suffix.lower() == ".json":
        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            return []
        keys = {"depends_on", "references", "supersedes", "source_id", "parent_id"}

        def walk(node: Any) -> None:
            if isinstance(node, dict):
                for key, child in node.items():
                    if key in keys:
                        refs.extend(split_references(child))
                    else:
                        walk(child)
            elif isinstance(node, list):
                for child in node:
                    walk(child)

        walk(value)
    elif path.suffix.lower() == ".csv":
        try:
            rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
        except csv.Error:
            return []
        if rows:
            for index, name in enumerate(rows[0]):
                if name in {"depends_on", "references", "supersedes", "source_id", "parent_id"}:
                    for row in rows[1:]:
                        if index < len(row):
                            refs.extend(split_references(row[index]))
    return [ref.split("#", 1)[0].strip() for ref in refs if ref and "://" not in ref and not ref.startswith(("./", "../", "/"))]


def iter_repository_documents() -> Iterable[Path]:
    skip = {".git", ".agents", ".claude", "node_modules", "__pycache__", "vendor", "routing-traces", "ablation-traces"}
    for root, dirs, files in os.walk(REPO_ROOT):
        dirs[:] = [name for name in dirs if name not in skip]
        for name in files:
            path = Path(root) / name
            if path.suffix.lower() in DOC_EXTENSIONS:
                yield path


def check_graph(paths: list[Path], findings: list[Finding], deleted_paths: list[Path] | None = None, base_sha: str = "HEAD") -> None:
    deleted_paths = deleted_paths or []
    changed_paths = {path.resolve() for path in [*paths, *deleted_paths]}
    index: dict[str, list[Path]] = {}
    refs_by_path: dict[Path, list[str]] = {}
    for path in iter_repository_documents():
        rel = relative_path(path)
        if rel.startswith("tools/oil-overlays/") or rel.startswith("skills/oil-ui/") or rel.startswith("skills/oil-frontend/"):
            continue
        text = read_text(path, [])
        if text is None:
            continue
        for identifier in document_ids(path, text):
            index.setdefault(identifier, []).append(path)
        refs_by_path[path.resolve()] = document_references(path, text)
    deleted_ids: set[str] = set()
    for path in deleted_paths:
        rel = relative_path(path)
        result = subprocess.run(
            ["git", "show", f"{base_sha}:{rel}"],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            deleted_ids.update(document_ids(path, result.stdout))
    for identifier, owners in index.items():
        if len(owners) > 1 and any(owner.resolve() in changed_paths for owner in owners):
            for owner in owners:
                if owner.resolve() in changed_paths:
                    add(findings, owner, "graph.duplicate-id", "error", f"Duplicate document id {identifier}: {', '.join(relative_path(item) for item in owners)}")
    for source, refs in refs_by_path.items():
        for ref in refs:
            if ref in index:
                continue
            if source in changed_paths or ref in deleted_ids:
                add(findings, source, "graph.unknown-reference", "error", f"Unknown document reference: {ref}")
    graph = {identifier: [ref for owner in owners for ref in refs_by_path.get(owner.resolve(), []) if ref in index] for identifier, owners in index.items()}
    visited: set[str] = set()
    active: list[str] = []

    def visit(node: str) -> None:
        if node in active:
            cycle = active[active.index(node):] + [node]
            cycle_paths = [owner for identifier in cycle for owner in index.get(identifier, [])]
            changed_owners = [owner for owner in cycle_paths if owner.resolve() in changed_paths]
            if changed_owners:
                add(findings, changed_owners[0], "graph.cycle", "error", "Document reference cycle: " + " -> ".join(cycle))
            return
        if node in visited:
            return
        active.append(node)
        for child in graph.get(node, []):
            visit(child)
        active.pop()
        visited.add(node)

    for identifier in graph:
        visit(identifier)


def mask_preserving_newlines(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def mask_quoted_examples(text: str) -> str:
    matches = list(re.finditer(r'("[^"\n]{1,200}"|“[^”\n]{1,200}”)', text))
    if not matches:
        return text
    cue = re.compile(r"\b(?:quotes?|quoted|examples?|sample|fixture|style guide)\b|引用|示例|样例|坏例|反例", re.IGNORECASE)
    chunks: list[str] = []
    cursor = 0
    for match in matches:
        prefix = text[max(0, match.start() - 80) : match.start()]
        suffix = text[match.end() : match.end() + 40]
        if not cue.search(prefix) and not cue.search(suffix):
            continue
        chunks.append(text[cursor : match.start()])
        chunks.append(mask_preserving_newlines(match.group(0)))
        cursor = match.end()
    chunks.append(text[cursor:])
    return "".join(chunks)


def mask_markdown_code(text: str) -> str:
    _, body, frontmatter = split_frontmatter(text)
    lines = body.splitlines(keepends=True)
    masked: list[str] = []
    fence: str | None = None
    for line in lines:
        stripped = line.lstrip()
        if line.startswith("    ") or line.startswith("\t"):
            masked.append(mask_preserving_newlines(line))
            continue
        if fence:
            masked.append(mask_preserving_newlines(line))
            if stripped.startswith(fence):
                fence = None
            continue
        match = re.match(r"(`{3,}|~{3,})", stripped)
        if match:
            fence = match.group(1)
            masked.append(mask_preserving_newlines(line))
            continue
        masked.append(line)
    prose = "".join(masked)
    prose = re.sub(r"<!--\s*unslop-examples:start\s*-->[\s\S]*?<!--\s*unslop-examples:end\s*-->", lambda m: mask_preserving_newlines(m.group(0)), prose)
    prose = re.sub(r"<!--.*?-->", lambda m: mask_preserving_newlines(m.group(0)), prose, flags=re.DOTALL)
    prose = re.sub(r"(`+)(.*?)\1", lambda m: mask_preserving_newlines(m.group(0)), prose, flags=re.DOTALL)
    prose = mask_quoted_examples(prose)
    return mask_preserving_newlines(frontmatter) + prose


def markdown_prose(text: str) -> str:
    prose = mask_markdown_code(text)
    prose = re.sub(r"(!?\[[^\]]*\])\(([^)]+)\)", lambda m: m.group(1) + "(" + mask_preserving_newlines(m.group(2)) + ")", prose)
    prose = re.sub(r"https?://\S+", lambda m: mask_preserving_newlines(m.group(0)), prose)
    return prose


def check_markdown(path: Path, text: str, contract: dict[str, Any], findings: list[Finding]) -> list[dict[str, str]]:
    frontmatter, _ = parse_frontmatter(text)
    for key in contract.get("required_frontmatter", []):
        if not frontmatter.get(key):
            add(findings, path, "frontmatter.required", "error", f"Missing required frontmatter field: {key}")
    status = frontmatter.get("status")
    if status and status not in VALID_STATUSES:
        add(findings, path, "frontmatter.status", "error", f"Invalid status {status!r}; expected one of {sorted(VALID_STATUSES)}")
    headings = re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", text, flags=re.MULTILINE)
    normalized = {re.sub(r"[^a-z0-9]+", " ", heading.lower()).strip() for heading in headings}
    for required in contract.get("required_headings", []):
        if re.sub(r"[^a-z0-9]+", " ", required.lower()).strip() not in normalized:
            add(findings, path, "heading.required", "error", f"Missing required heading: {required}")
    if "final-newline" in contract.get("checks", []) and not text.endswith("\n"):
        add(findings, path, "file.final-newline", "error", "File must end with a newline")
    if "local-links" in contract.get("checks", []):
        link_text = mask_markdown_code(text)
        definitions = {
            match.group(1).strip().lower(): match.group(2).strip()
            for match in re.finditer(r"^\s{0,3}\[([^\]]+)\]:\s*(\S+)", link_text, flags=re.MULTILINE)
        }
        targets: list[tuple[str, int]] = []
        for match in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", link_text):
            raw = match.group(1).strip()
            targets.append((raw.split()[0] if raw else "", match.start()))
        for match in re.finditer(r"\[[^\]]+\]\[([^\]]+)\]", link_text):
            target = definitions.get(match.group(1).strip().lower(), "")
            targets.append((target, match.start()))
        for match in re.finditer(r"\bhref\s*=\s*[\"']([^\"']+)[\"']", link_text, flags=re.IGNORECASE):
            targets.append((match.group(1).strip(), match.start()))
        seen_targets: set[tuple[str, int]] = set()
        for target, position in targets:
            if (target, position) in seen_targets:
                continue
            seen_targets.add((target, position))
            if not target or target.startswith(("#", "http://", "https://", "mailto:")) or "://" in target:
                continue
            target = target.split("#", 1)[0].split("?", 1)[0].strip("<>")
            if not target:
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                line = text.count("\n", 0, position) + 1
                add(findings, path, "link.local", "error", f"Local link target does not exist: {target}", line=line)
    if contract.get("prose", True):
        return [{"id": "markdown", "text": markdown_prose(text)}]
    return []


def json_prose_items(value: Any, fields: list[str]) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []

    def walk(node: Any, path: str, key: str = "") -> None:
        if isinstance(node, dict):
            for child_key, child in node.items():
                walk(child, f"{path}.{child_key}" if path else child_key, child_key)
        elif isinstance(node, list):
            for index, child in enumerate(node):
                walk(child, f"{path}[{index}]", key)
        elif isinstance(node, str):
            parts = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", path)
            if key in NON_PROSE_KEYS or not any(part in fields for part in parts):
                return
            if len(node.strip()) < 12 or "://" in node:
                return
            items.append({"id": path, "text": node})

    walk(value, "")
    return items


def check_json(path: Path, text: str, contract: dict[str, Any], findings: list[Finding]) -> tuple[Any, list[dict[str, str]]]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        add(findings, path, "json.parse", "error", exc.msg, line=exc.lineno, column=exc.colno)
        return None, []
    if not text.endswith("\n"):
        add(findings, path, "file.final-newline", "error", "File must end with a newline")
    schema_name = contract.get("schema")
    if schema_name == "eval-cases.schema.json" and (not isinstance(value, dict) or value.get("schema_version") != 2):
        add(
            findings,
            path,
            "schema.version",
            "error",
            "eval-cases must use schema_version 2; run scripts/migrate.py --contract eval-cases --write <file>",
            location="$.schema_version",
        )
        return value, json_prose_items(value, contract.get("prose_fields", [])) if isinstance(value, dict) else []
    if schema_name:
        try:
            import jsonschema
        except ImportError:
            add(
                findings,
                path,
                "dependency.jsonschema",
                "error",
                "jsonschema is required for schema validation; install requirements.txt from the doc-guard skill directory",
            )
        else:
            schema = json.loads((SKILL_DIR / "schemas" / schema_name).read_text(encoding="utf-8"))
            validator = jsonschema.Draft202012Validator(schema)
            for error in sorted(validator.iter_errors(value), key=lambda item: list(item.absolute_path)):
                location = "$" + "".join(f"[{part!r}]" if isinstance(part, int) else f".{part}" for part in error.absolute_path)
                add(findings, path, "json.schema", "error", error.message, location=location)
    items = json_prose_items(value, contract.get("prose_fields", [])) if contract.get("prose_fields") else []
    return value, items


def check_csv(path: Path, text: str, contract: dict[str, Any], findings: list[Finding]) -> list[dict[str, str]]:
    if not text.endswith("\n"):
        add(findings, path, "file.final-newline", "error", "File must end with a newline")
    schema_name = contract.get("schema")
    schema = json.loads((SKILL_DIR / "schemas" / schema_name).read_text(encoding="utf-8")) if schema_name else {}
    delimiter = schema.get("delimiter", ",")
    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True))
    except csv.Error as exc:
        add(findings, path, "csv.parse", "error", str(exc))
        return []
    if not rows:
        add(findings, path, "csv.empty", "error", "CSV file is empty")
        return []
    header = rows[0]
    if not header or any(not cell.strip() for cell in header):
        add(findings, path, "csv.header", "error", "CSV header must not contain empty names")
    duplicates = sorted({name for name in header if header.count(name) > 1})
    if duplicates:
        add(findings, path, "csv.header", "error", f"Duplicate CSV columns: {', '.join(duplicates)}")
    for line_number, row in enumerate(rows[1:], start=2):
        if len(row) != len(header):
            add(findings, path, "csv.width", "error", f"Expected {len(header)} columns, found {len(row)}", line=line_number)
    if schema:
        by_name = {column["name"]: column for column in schema["columns"]}
        for column in schema["columns"]:
            if column.get("required") and column["name"] not in header:
                add(findings, path, "csv.schema", "error", f"Missing required column: {column['name']}", line=1)
        for line_number, row in enumerate(rows[1:], start=2):
            for index, name in enumerate(header):
                column = by_name.get(name)
                if not column or index >= len(row):
                    continue
                cell = row[index]
                if column.get("required") and not cell:
                    add(findings, path, "csv.schema", "error", f"Required value is empty: {name}", line=line_number, location=f"row {line_number}, column {name}")
                if "enum" in column and cell not in column["enum"]:
                    add(findings, path, "csv.schema", "error", f"Value for {name} must be one of {column['enum']}: {cell}", line=line_number, location=f"row {line_number}, column {name}")
                kind = column.get("type")
                if cell and kind == "integer" and not re.fullmatch(r"-?\d+", cell):
                    add(findings, path, "csv.schema", "error", f"Value for {name} must be an integer: {cell}", line=line_number, location=f"row {line_number}, column {name}")
                if cell and kind == "number":
                    try:
                        float(cell)
                    except ValueError:
                        add(findings, path, "csv.schema", "error", f"Value for {name} must be a number: {cell}", line=line_number, location=f"row {line_number}, column {name}")
    prose_columns = set(contract.get("prose_columns", []))
    items = []
    for line_number, row in enumerate(rows[1:], start=2):
        for index, name in enumerate(header):
            if name in prose_columns and index < len(row) and len(row[index].strip()) >= 12:
                items.append({"id": f"row {line_number}, column {name}", "text": row[index]})
    return items


def lint_prose(items: list[dict[str, str]], findings: list[Finding], allowed_terms: Iterable[str] = (), profile: str = "technical") -> None:
    if not items:
        return
    try:
        proc = subprocess.run(
            ["node", str(PROSE_SCRIPT)],
            input=json.dumps({"profile": profile, "items": items, "allowed_terms": list(allowed_terms)}, ensure_ascii=False),
            text=True,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        add(findings, Path("."), "dependency.node", "error", "Node.js is required for prose linting")
        return
    if proc.returncode != 0:
        detail = proc.stderr.strip().splitlines()[0] if proc.stderr.strip() else "unknown engine error"
        add(findings, Path("."), "prose.engine", "error", f"Prose engine failed: {detail}")
        return
    try:
        results = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        add(findings, Path("."), "prose.engine", "error", f"Prose engine returned invalid JSON: {exc}")
        return
    by_id = {item["id"]: item for item in items}
    for result in results:
        item = by_id[result["id"]]
        path = Path(item["path"])
        for issue in result["issues"]:
            severity = "error" if issue["severity"] == "strong" else "warning"
            location = "" if result["id"] == "markdown" else result["id"]
            catalog = copy_catalog().get(issue["rule"], {})
            suggestion = issue.get("suggestion") or catalog.get("suggestion", "")
            reason = issue.get("why") or catalog.get("reason", "")
            add(
                findings,
                path,
                f"prose.{issue['rule']}",
                severity,
                issue["name"],
                line=issue.get("line"),
                column=issue.get("column"),
                location=location,
                suggestion=suggestion,
                evidence=issue.get("text", ""),
                reason=reason,
                range_unit=issue.get("range_unit", ""),
                profile=profile,
                rules_version=issue.get("rules_version") or result["rules_version"],
            )


def expand_paths(raw_paths: Iterable[str]) -> list[Path]:
    paths: list[Path] = []
    for raw in raw_paths:
        path = Path(raw)
        if path.is_dir():
            paths.extend(sorted(item for item in path.rglob("*") if item.is_file() and item.suffix.lower() in DOC_EXTENSIONS))
        else:
            paths.append(path)
    unique: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        resolved = path.resolve()
        rel = resolved.relative_to(REPO_ROOT).as_posix() if resolved.is_relative_to(REPO_ROOT) else ""
        if "/doc-guard/vendor/" in f"/{rel}" or "/doc-guard/assets/ai-style/" in f"/{rel}":
            continue
        if rel.startswith("tools/oil-overlays/") or rel.startswith("skills/oil-ui/") or rel.startswith("skills/oil-frontend/"):
            continue
        if resolved not in seen:
            seen.add(resolved)
            unique.append(resolved)
    return unique


def normalized_reason_suggestion(tool: str, rule: str, message: str) -> tuple[str, str]:
    reason = message
    suggestion = ""
    if rule == "heading.required":
        suggestion = f"Add the required heading: {message.removeprefix('Missing required heading: ')}"
    elif rule == "image.missing":
        suggestion = "Create the image or update the link."
    elif rule == "image.alt":
        suggestion = "Add descriptive alt text."
    elif rule == "source.missing":
        suggestion = "Provide --source or add the default source file."
    elif rule == "type.invalid":
        suggestion = "Use a supported article type: prd, adr, plan, report, or rules."
    elif rule == "fact-gate":
        suggestion = "Restore the missing or changed source fact."
    elif tool == "markdownlint" and rule == "process":
        suggestion = "Install or repair markdownlint-cli2, then rerun."
    elif re.match(r"^(?:Use|Avoid|Remove|Replace|Add|Keep|Turn)\b", message):
        suggestion = message
    return reason, suggestion


def run_article_audit(path: Path, source: Path | None, article_type: str, findings: list[Finding]) -> dict[str, Any]:
    if not ARTICLE_SCRIPT.exists():
        add(findings, ARTICLE_SCRIPT, "dependency.doc-studio", "error", "--article-type requires the doc-studio skill")
        return {"status": "skipped", "reason": "doc-studio is not installed"}
    command = ["node", str(ARTICLE_SCRIPT), str(path), "--type", article_type, "--format", "json", "--repo-root", str(REPO_ROOT)]
    if source is not None:
        command.extend(["--source", str(source), "--skip-fact-gate"])
    try:
        completed = subprocess.run(command, cwd=REPO_ROOT, text=True, capture_output=True, check=False)
    except OSError as exc:
        add(findings, Path("."), "dependency.node", "error", f"Node.js is required for article checks: {exc}")
        return {"status": "skipped", "reason": "Node.js is unavailable"}
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        add(findings, Path("."), "article.parse", "error", completed.stderr or completed.stdout or "article check returned invalid JSON")
        return {"status": "ran", "exit_code": completed.returncode}
    for item in payload.get("findings", []):
        item_path = Path(item["file"])
        if not item_path.is_absolute():
            item_path = (REPO_ROOT / item_path).resolve()
        reason, suggestion = normalized_reason_suggestion("doc-studio-articles", item["rule"], item["message"])
        add(
            findings,
            item_path,
            item["rule"],
            item["severity"],
            item["message"],
            line=item.get("line"),
            tool="doc-studio-articles",
            reason=reason,
            suggestion=suggestion,
        )
    return {"status": "ran", "exit_code": completed.returncode}


def run_full_audit(paths: list[Path], base_sha: str, strict: bool, findings: list[Finding]) -> dict[str, Any]:
    if not AUDIT_SCRIPT.exists():
        add(findings, AUDIT_SCRIPT, "dependency.doc-studio", "error", "--full requires the doc-studio skill")
        return {}
    command = [sys.executable, str(AUDIT_SCRIPT), *map(str, paths), "--base-sha", base_sha, "--format", "json", "--skip-doc-guard", "--repo-root", str(REPO_ROOT)]
    if strict:
        command.append("--strict")
    completed = subprocess.run(command, cwd=REPO_ROOT, text=True, capture_output=True, check=False)
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        add(findings, Path("."), "audit.parse", "error", completed.stderr or completed.stdout or "doc-studio audit returned invalid JSON")
        return {}
    for item in payload.get("findings", []):
        path = Path(item["path"])
        if not path.is_absolute():
            path = (REPO_ROOT / path).resolve()
        reason, suggestion = normalized_reason_suggestion(item.get("tool", "doc-studio"), item["rule"], item["message"])
        add(
            findings,
            path,
            item["rule"],
            item["severity"],
            item["message"],
            line=item.get("line"),
            column=item.get("column"),
            location=item.get("location", ""),
            suggestion=item.get("suggestion") or suggestion,
            tool=item.get("tool", "doc-studio"),
            evidence=item.get("evidence", ""),
            reason=item.get("reason") or reason,
            range_unit=item.get("range_unit", ""),
        )
    return payload.get("tools", {})


def collect_file_details(findings: list[Finding], paths: Iterable[Path]) -> list[dict[str, Any]]:
    ordered: list[Path] = []
    seen: set[str] = set()
    for path in [*paths, *(resolve_display_path(item.path) for item in findings)]:
        key = str(path.resolve())
        if key not in seen:
            seen.add(key)
            ordered.append(path.resolve())
    details: list[dict[str, Any]] = []
    cache: dict[str, list[str] | None] = {}
    for path in ordered:
        lines: list[str] | None = None
        if path.is_file():
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                lines = None
        cache[str(path)] = lines
        details.append({
            "path": display_path(path),
            "lines": len(lines) if lines is not None else None,
            "findings": 0,
            "failures": 0,
        })
    by_path: dict[str, dict[str, Any]] = {}
    for item in details:
        resolved = resolve_display_path(item["path"])
        by_path[str(resolved)] = item
    for finding in findings:
        path = resolve_display_path(finding.path)
        item = by_path.get(str(path))
        lines = cache.get(str(path))
        finding.file_lines = len(lines) if lines is not None else None
        if lines is not None and finding.line is not None and 1 <= finding.line <= len(lines):
            if path.suffix.lower() in MARKDOWN_EXTENSIONS or finding.rule.startswith("config."):
                finding.source_line = lines[finding.line - 1].strip()
        if item is not None:
            item["findings"] += 1
    return details


def render(findings: list[Finding], output_format: str, fail_on: str, files: list[dict[str, Any]], tools: dict[str, Any] | None = None) -> None:
    threshold = SEVERITY_RANK[fail_on]
    failures = [finding for finding in findings if SEVERITY_RANK[finding.severity] >= threshold]
    for item in files:
        resolved = resolve_display_path(item["path"])
        item["failures"] = sum(str(resolve_display_path(finding.path)) == str(resolved) for finding in failures)
    summary: dict[str, Any] = {
        "files": files,
        "findings": len(findings),
        "failures": len(failures),
        "fail_on": fail_on,
    }
    if tools is not None:
        summary["tools"] = tools
    if output_format == "json":
        print(json.dumps({"summary": summary, "findings": [asdict(item) for item in findings]}, ensure_ascii=False, indent=2))
        return
    if output_format == "github":
        for finding in findings:
            props = f"file={finding.path}"
            if finding.line is not None:
                props += f",line={finding.line}"
            if finding.column is not None:
                props += f",col={finding.column}"
            message = f"{finding.severity} [{finding.rule}] {finding.message}"
            if finding.location:
                message += f" [{finding.location}]"
            if finding.evidence:
                message += f" Text: {finding.evidence}"
            if finding.suggestion:
                message += f" Suggestion: {finding.suggestion}"
            print(f"::{finding.severity} {props}::{message}")
        return
    findings_by_path: dict[str, list[Finding]] = {}
    for finding in findings:
        findings_by_path.setdefault(str(resolve_display_path(finding.path)), []).append(finding)
    for item in files:
        resolved = resolve_display_path(item["path"])
        line_count = "unknown lines" if item["lines"] is None else f"{item['lines']} lines"
        print(f"{item['path']} ({line_count}, {item['findings']} finding(s), {item['failures']} failure(s))")
        for finding in findings_by_path.get(str(resolved), []):
            location = f"{finding.line or 1}:{finding.column or 1}" if finding.line is not None else "1:1"
            print(f"  {location} {finding.severity} [{finding.rule}] {finding.message}")
            if finding.location:
                print(f"    location: {finding.location}")
            if finding.evidence:
                print(f"    text: {finding.evidence}")
            if finding.source_line:
                print(f"    source: {finding.source_line}")
            if finding.reason and finding.reason != finding.message:
                print(f"    reason: {finding.reason}")
            if finding.suggestion:
                print(f"    suggestion: {finding.suggestion}")
    print(f"doc-guard: {len(files)} file(s), {len(findings)} finding(s), {len(failures)} at or above {fail_on}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate repository documents and prose")
    parser.add_argument("paths", nargs="*", help="Files or directories to check")
    parser.add_argument("--format", choices=["text", "json", "github"], default="text")
    parser.add_argument("--fail-on", choices=["error", "warning", "suggestion"], default="error")
    parser.add_argument("--no-prose", action="store_true", help="Skip prose linting")
    parser.add_argument("--profile", default="technical", metavar="NAME", help="Prose profile: technical, pr, chat, article, email, academic, social, rules, commit, code-comment, or translation")
    parser.add_argument("--full", action="store_true", help="Run doc-guard plus the doc-studio mature-tool audit")
    parser.add_argument("--strict", action="store_true", help="With --full, fail when a required audit tool is skipped")
    parser.add_argument("--source", type=Path, help="Source packet for deterministic fact preservation checks")
    parser.add_argument("--article-type", help="Run article structure and image checks for prd, adr, plan, report, or rules")
    parser.add_argument("--allow-term", action="append", default=[], metavar="TERM", help="Allow an exact project vocabulary term in prose linting")
    parser.add_argument("--base-sha", default="HEAD", help="Git revision used to identify committed deletions")
    parser.add_argument("--text", help="Lint an inline text snippet instead of files")
    args = parser.parse_args()
    if args.text is None and not args.paths:
        parser.error("at least one path or --text is required")
    if args.text is not None and args.paths:
        parser.error("--text cannot be combined with paths")
    if args.text is not None and (args.full or args.strict or args.source or args.article_type or args.no_prose):
        parser.error("--text only supports prose linting with --profile, --allow-term, --format, and --fail-on")
    try:
        profiles = load_profiles()
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"cannot load prose profiles: {exc}")
    if args.profile not in profiles.get("profiles", {}):
        parser.error(f"unknown prose profile: {args.profile}")
    if args.source and len(args.paths) != 1:
        parser.error("--source requires exactly one candidate path")
    if args.article_type and len(args.paths) != 1:
        parser.error("--article-type requires exactly one candidate path")
    if args.strict and not args.full:
        parser.error("--strict requires --full")
    contracts = json.loads(CONTRACTS_PATH.read_text(encoding="utf-8"))
    findings: list[Finding] = []
    allowed_terms = load_allowed_terms(args.allow_term, findings)
    if args.text is not None:
        lint_prose([{"id": "text", "path": "<text>", "text": markdown_prose(args.text)}], findings, allowed_terms, args.profile)
        lines = args.text.splitlines()
        for finding in findings:
            if finding.path == "." and finding.rule in {"dependency.node", "prose.engine"}:
                finding.path = "<text>"
            if finding.path != "<text>":
                continue
            finding.file_lines = len(lines)
            if finding.line is not None and 1 <= finding.line <= len(lines):
                finding.source_line = lines[finding.line - 1].strip()
        threshold = SEVERITY_RANK[args.fail_on]
        failures = sum(SEVERITY_RANK[finding.severity] >= threshold for finding in findings)
        files = collect_file_details([finding for finding in findings if finding.path != "<text>"], [])
        files.insert(0, {"path": "<text>", "lines": len(lines), "findings": sum(finding.path == "<text>" for finding in findings), "failures": sum(finding.path == "<text>" and SEVERITY_RANK[finding.severity] >= threshold for finding in findings)})
        render(findings, args.format, args.fail_on, files)
        return 1 if failures else 0
    source_text = read_text(args.source, findings) if args.source else None
    manifest = load_manifest(findings)
    checked_paths = expand_paths(args.paths)
    if args.article_type and (len(checked_paths) != 1 or not checked_paths[0].is_file()):
        parser.error("--article-type requires exactly one existing file")
    deleted_paths: list[Path] = []
    for path in checked_paths:
        if not path.exists():
            rel = relative_path(path)
            existed = subprocess.run(
                ["git", "show", f"{args.base_sha}:{rel}"],
                cwd=REPO_ROOT,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            ).returncode == 0
            if existed:
                deleted_paths.append(path)
                continue
            add(findings, path, "file.missing", "error", "Path does not exist")
            continue
        text = read_text(path, findings)
        if text is None:
            continue
        contract_type, contract = select_contract(path, text, contracts)
        if contract_type == "unknown":
            add(findings, path, "contract.unknown", "error", "No document contract matches this file")
            continue
        check_directory_policy(path, contract_type, contract, text, manifest, findings)
        if contract.get("id_required") and not document_id(path, text):
            add(findings, path, "id.required", "error", "Document contract requires a stable id")
        items: list[dict[str, str]] = []
        if path.suffix.lower() in MARKDOWN_EXTENSIONS:
            items = check_markdown(path, text, contract, findings)
        elif path.suffix.lower() == ".json":
            _, items = check_json(path, text, contract, findings)
        elif path.suffix.lower() == ".csv":
            items = check_csv(path, text, contract, findings)
        if source_text is not None:
            fact_result = compare_facts(source_text, text)
            for error in fact_result["errors"]:
                detail = error.get("values", error)
                add(findings, path, error["rule"], "error", f"Source fact changed: {detail}")
            for warning in fact_result["warnings"]:
                detail = warning.get("values", warning)
                add(findings, path, warning["rule"], "warning", f"Source fact added or changed: {detail}")
        if not args.no_prose and items:
            for item in items:
                item["path"] = str(path)
            lint_prose(items, findings, allowed_terms, args.profile)
    check_graph(checked_paths, findings, deleted_paths, args.base_sha)
    tools = run_full_audit(checked_paths, args.base_sha, args.strict, findings) if args.full else None
    if args.article_type:
        tools = tools if tools is not None else {}
        tools["doc-studio-articles"] = run_article_audit(checked_paths[0], args.source, args.article_type, findings)
    files = collect_file_details(findings, checked_paths)
    render(findings, args.format, args.fail_on, files, tools)
    threshold = SEVERITY_RANK[args.fail_on]
    return 1 if any(SEVERITY_RANK[finding.severity] >= threshold for finding in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
