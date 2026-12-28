#!/usr/bin/env python3
"""Verify the pinned Pstack migration manifest against the working tree."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def audit(root: Path, manifest_path: Path, *, require_full: bool = True) -> list[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    if require_full and len(manifest.get("skills", [])) != 60:
        errors.append("manifest must cover 60 upstream skill directories")
    seen: set[str] = set()
    for row in manifest.get("skills", []):
        source = row["source"]
        if source in seen:
            errors.append(f"duplicate source: {source}")
        seen.add(source)
        target = root / "skills" / row["target"]
        if row["status"] == "excluded":
            if source != "poteto-mode" or target.exists():
                errors.append(f"invalid exclusion: {source}")
            continue
        if row["status"] == "removed":
            if target.exists():
                errors.append(f"removed skill still present: {source}")
            continue
        if not (target / "SKILL.md").is_file():
            errors.append(f"missing entry: {source} -> {row['target']}")
        if not (target / "LICENSE").is_file():
            errors.append(f"missing LICENSE: {row['target']}")
        for item in row.get("files", []):
            path = target / item["path"]
            if item.get("missing"):
                errors.append(f"manifest records missing file: {source}/{item['path']}")
                continue
            if not path.is_file():
                errors.append(f"missing resource: {source}/{item['path']}")
                continue
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != item.get("local_sha256"):
                errors.append(f"hash changed since manifest: {source}/{item['path']}; regenerate the manifest")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args(argv)
    manifest = args.manifest or args.root / "docs" / "pstack-skill-coverage.json"
    errors = audit(args.root, manifest)
    for error in errors:
        print(f"error: {error}")
    print(f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
