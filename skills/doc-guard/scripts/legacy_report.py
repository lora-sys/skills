#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("doc_guard_check", SKILL_DIR / "scripts" / "check.py")
assert SPEC and SPEC.loader
check = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = check
SPEC.loader.exec_module(check)


def collect() -> dict:
    contracts = json.loads(check.CONTRACTS_PATH.read_text(encoding="utf-8"))
    batches: dict[str, dict] = defaultdict(lambda: {"files": 0, "issues": Counter(), "paths": []})
    total = 0
    for path in check.iter_repository_documents():
        rel = check.relative_path(path)
        if "/doc-guard/vendor/" in f"/{rel}" or "/doc-guard/assets/ai-style/" in f"/{rel}":
            continue
        text = check.read_text(path, [])
        if text is None:
            continue
        contract_type, contract = check.select_contract(path, text, contracts)
        if contract_type == "unknown":
            continue
        issues: list[str] = []
        governed = rel.split("/", 1)[0] in {"docs", "trace-evals"} or "/references/" in f"/{rel}"
        if path.suffix.lower() in check.MARKDOWN_EXTENSIONS:
            frontmatter, _ = check.parse_frontmatter(text)
            required = list(contract.get("required_frontmatter", []))
            if governed:
                required = list(dict.fromkeys(required + ["doc_type", "id", "owner", "status"]))
            for key in required:
                if not frontmatter.get(key):
                    issues.append(f"missing frontmatter {key}")
        if contract.get("id_required") and not check.document_id(path, text):
            issues.append("missing stable id")
        if governed and path.suffix.lower() == ".json" and not check.document_id(path, text):
            issues.append("missing stable id")
        if contract_type == "eval-cases":
            try:
                version = json.loads(text).get("schema_version")
            except json.JSONDecodeError:
                version = None
            if version != 2:
                issues.append(f"schema_version {version!r} -> 2")
        if not issues:
            continue
        total += 1
        top = rel.split("/", 1)[0]
        batch = batches[top]
        batch["files"] += 1
        batch["issues"].update(issues)
        batch["paths"].append({"path": rel, "type": contract_type, "issues": issues})
    for data in batches.values():
        data["paths"].sort(key=lambda item: item["path"])
    return {
        "schema_version": 1,
        "id": "EVAL-DOC-GUARD-LEGACY",
        "total_files": total,
        "batches": [
            {"directory": directory, "files": data["files"], "issues": dict(sorted(data["issues"].items())), "paths": data["paths"]}
            for directory, data in sorted(batches.items())
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate legacy document migration backlog")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = collect()
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
