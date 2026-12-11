#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path
from typing import Any


def eval_cases_v1_to_v2(document: dict[str, Any], path: Path) -> dict[str, Any]:
    document["schema_version"] = 2
    if not document.get("id"):
        stem = re.sub(r"[^A-Za-z0-9]+", "-", path.stem).strip("-").upper()
        document["id"] = f"EVAL-{stem or 'DOCUMENT'}"
    for case in document.get("cases", []):
        case.setdefault("priority", "normal")
    return document


MIGRATIONS = {
    ("eval-cases", 1): eval_cases_v1_to_v2,
}


def migrate(path: Path, contract: str) -> tuple[bool, str]:
    document = json.loads(path.read_text(encoding="utf-8"))
    version = document.get("schema_version")
    if version == 2 and contract == "eval-cases":
        return False, "already at schema_version 2"
    migration = MIGRATIONS.get((contract, version))
    if migration is None:
        raise ValueError(f"{path}: no migration for {contract} schema_version {version!r}")
    migrated = migration(copy.deepcopy(document), path)
    return migrated != document, f"{contract} {version} -> {migrated.get('schema_version')}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate document schemas")
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--contract", required=True)
    parser.add_argument("--write", action="store_true", help="Write migrated files; default is dry-run")
    args = parser.parse_args()
    failed = False
    for raw in args.paths:
        path = Path(raw)
        try:
            changed, message = migrate(path, args.contract)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            failed = True
            continue
        if changed and args.write:
            document = json.loads(path.read_text(encoding="utf-8"))
            migration = MIGRATIONS[(args.contract, document["schema_version"])]
            document = migration(document, path)
            path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{path}: {message}{' (written)' if changed and args.write else ''}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
