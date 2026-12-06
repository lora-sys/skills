#!/usr/bin/env python3
"""Inventory agent-facing text and flag files missing a policy entry."""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from skill_audit import outside_code_lines, tracked_files  # noqa: E402

TEXT_SUFFIXES = {".md", ".mdc"}
SKIP_LINE_RE = re.compile(r"^\s*(#|[-*_]{3,}\s*$|\|?\s*:?-{3,})")
DATE_RE = re.compile(r"\b(?:19|20)\d{2}-\d{2}\b|历史|旧版|superseded|deprecated|legacy", re.IGNORECASE)
CODE_REF_RE = re.compile(r"file:line|`[^`]+\.(?:py|ts|tsx|js|json|md|ya?ml|sh|toml)`|`[a-z0-9-]+/[^`]+`")
RULE_RE = re.compile(r"必须|不得|禁止|只能|务必|\bmust\b|\bnever\b|\bonly\b|\brequired\b", re.IGNORECASE)
CHECK_RE = re.compile(r"test|lint|audit|\bci\b|python3|npx|git|curl|check|schema|\btype", re.IGNORECASE)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_policy(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def match_rule(path: str, rules: list[dict[str, Any]]) -> dict[str, Any] | None:
    for rule in rules:
        if fnmatch.fnmatchcase(path, rule["glob"]):
            return rule
    return None


def body_without_frontmatter(text: str) -> str:
    if not text.startswith("---"):
        return text
    end = text.find("\n---", 3)
    if end == -1:
        return text
    end = text.find("\n", end + 1)
    prefix = text[: end + 1]
    return "".join("\n" if char == "\n" else " " for char in prefix) + text[end + 1 :]


def classify(line: str) -> str:
    if DATE_RE.search(line):
        return "historical"
    if CODE_REF_RE.search(line):
        return "restates-code"
    if RULE_RE.search(line) and CHECK_RE.search(line):
        return "enforceable"
    return "irreducible-judgment"


def inspect(root: Path, policy: dict[str, Any]) -> dict[str, Any]:
    rules = policy["rules"]
    defaults = policy.get("defaults", {})
    files: list[dict[str, Any]] = []
    unclassified: list[str] = []
    budget_violations: list[dict[str, Any]] = []
    budgets = policy.get("budgets", {})
    totals: Counter[str] = Counter()
    scopes: Counter[str] = Counter()
    classes: Counter[str] = Counter()
    for relative in tracked_files(root):
        path = root / relative
        if path.suffix.lower() not in TEXT_SUFFIXES or not path.is_file():
            continue
        rule = match_rule(relative, rules)
        if rule is None:
            unclassified.append(relative)
            continue
        raw = path.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        seen: set[str] = set()
        claims: Counter[str] = Counter()
        examples: list[dict[str, str]] = []
        for number, line in outside_code_lines(body_without_frontmatter(text)):
            stripped = line.strip()
            if not stripped or SKIP_LINE_RE.match(stripped):
                continue
            statement = re.sub(r"\s+", " ", stripped)
            if not statement or statement in seen:
                continue
            seen.add(statement)
            kind = rule["classification"] if rule["scope"] in {"fixture", "upstream"} else classify(stripped)
            claims[kind] += 1
            if len(examples) < 3:
                examples.append({"line": str(number), "kind": kind, "text": stripped[:160]})
        entry = {
            "path": relative,
            "bytes": len(raw),
            "lines": text.count("\n") + (0 if text.endswith("\n") else 1),
            "scope": rule["scope"],
            "role": rule["classification"],
            "resident": rule["scope"] == "resident",
            "consumer": defaults.get("consumer", "claude/codex/opencode"),
            "owner": rule.get("owner", defaults.get("owner", "lora-sys")),
            "last_verified": rule.get("last_verified", defaults.get("last_verified")),
            "checker": rule.get("checker"),
            "claims": dict(claims),
            "examples": examples,
        }
        files.append(entry)
        if relative in budgets and len(raw) > budgets[relative]:
            budget_violations.append(
                {"path": relative, "bytes": len(raw), "max_bytes": budgets[relative]}
            )
        totals["files"] += 1
        totals["bytes"] += len(raw)
        if entry["resident"]:
            totals["resident_bytes"] += len(raw)
            totals["resident_files"] += 1
        scopes[rule["scope"]] += 1
        for kind, count in claims.items():
            classes[kind] += count
    return {
        "schema_version": 1,
        "generated_at": now(),
        "policy_version": policy.get("schema_version"),
        "totals": dict(totals),
        "scopes": dict(scopes),
        "claims": dict(classes),
        "files": files,
        "unclassified": unclassified,
        "budget_violations": budget_violations,
    }


def render_markdown(payload: dict[str, Any]) -> str:
    totals = payload["totals"]
    lines = [
        "# Agent text inventory",
        "",
        f"Generated: `{payload['generated_at']}`",
        "",
        "Claims are keyword candidates, not human labels.",
        "",
        "## Totals",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Files | {totals.get('files', 0)} |",
        f"| Bytes | {totals.get('bytes', 0)} |",
        f"| Resident files | {totals.get('resident_files', 0)} |",
        f"| Resident bytes | {totals.get('resident_bytes', 0)} |",
    ]
    if payload["unclassified"]:
        lines += ["", "## Unclassified", ""]
        lines += [f"- `{path}`" for path in payload["unclassified"]]
    if payload["budget_violations"]:
        lines += ["", "## Budget violations", "", "| File | Bytes | Max |", "|---|---:|---:|"]
        for item in payload["budget_violations"]:
            lines.append(f"| `{item['path']}` | {item['bytes']} | {item['max_bytes']} |")
    lines += ["", "## Scopes", "", "| Scope | Files |", "|---|---:|"]
    for scope, count in sorted(payload["scopes"].items()):
        lines.append(f"| {scope} | {count} |")
    lines += ["", "## Claim candidates", "", "| Class | Lines |", "|---|---:|"]
    for kind, count in sorted(payload["claims"].items()):
        lines.append(f"| {kind} | {count} |")
    largest = sorted(payload["files"], key=lambda item: item["bytes"], reverse=True)[:15]
    lines += ["", "## Largest files", "", "| File | Bytes | Scope |", "|---|---:|---|"]
    for item in largest:
        lines.append(f"| `{item['path']}` | {item['bytes']} | {item['scope']} |")
    candidates = sorted(
        (item for item in payload["files"] if item["claims"].get("enforceable")),
        key=lambda item: item["claims"].get("enforceable", 0),
        reverse=True,
    )[:15]
    if candidates:
        lines += ["", "## Enforcement candidates", "", "| File | Enforceable lines |", "|---|---:|"]
        for item in candidates:
            lines.append(f"| `{item['path']}` | {item['claims']['enforceable']} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=TOOLS.parent)
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--md", type=Path)
    parser.add_argument("--check", action="store_true", help="Fail when a text file has no policy entry")
    args = parser.parse_args()
    root = args.root.resolve()
    policy_path = args.policy or (root / "tools" / "agent-text-policy.json")
    payload = inspect(root, load_policy(policy_path))
    if args.check and payload["unclassified"]:
        for path in payload["unclassified"]:
            print(f"unclassified agent-facing text: {path}", file=sys.stderr)
        return 1
    if args.check and payload["budget_violations"]:
        for item in payload["budget_violations"]:
            print(
                f"resident text over budget: {item['path']} "
                f"({item['bytes']} > {item['max_bytes']} bytes)",
                file=sys.stderr,
            )
        return 1
    if args.json:
        args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md:
        args.md.write_text(render_markdown(payload), encoding="utf-8")
    if not args.json and not args.md:
        print(json.dumps({"totals": payload["totals"], "unclassified": payload["unclassified"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
