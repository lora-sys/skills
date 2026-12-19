#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "skills" / "doc-guard" / "assets" / "ai-style"
CATALOG = ROOT / "skills" / "doc-studio" / "assets" / "banned-expressions.json"


def build() -> dict:
    languages: dict[str, list[dict]] = {}
    versions: list[str] = []
    for language in ("en", "zh"):
        pack = json.loads((PACK_DIR / f"{language}.json").read_text(encoding="utf-8"))
        local = json.loads((PACK_DIR / f"local-{language}.json").read_text(encoding="utf-8"))
        versions.append(f"{pack['version']}+{local['version']}")
        items: list[dict] = []
        for rule in [*pack["rules"], *local["rules"]]:
            detect = rule.get("detect", {})
            if detect.get("type") != "regex":
                continue
            items.append({
                "id": rule["id"],
                "pattern": detect["pattern"],
                "example": rule.get("before", ""),
                "reason": rule.get("reason", ""),
                "suggestion": rule.get("after", ""),
                "severity": rule["severity"],
                "match_type": "regex",
            })
        languages[language] = items
    return {
        "version": "+".join(versions),
        "source": "Naturable rules 1.2.0 with Lora scenario packs",
        "source_url": "https://github.com/GUCCI-atlasv/naturable-rules",
        "license": "CC-BY-4.0",
        "languages": languages,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize the copy catalog from doc-guard rule packs")
    parser.add_argument("--check", action="store_true", help="Check drift without writing")
    args = parser.parse_args()
    payload = build()
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        current = CATALOG.read_text(encoding="utf-8") if CATALOG.exists() else ""
        if current != rendered:
            print("error: banned-expressions.json is out of sync with the rule packs")
            return 1
        print("ai-style catalog: in sync")
        return 0
    CATALOG.write_text(rendered, encoding="utf-8")
    print(f"wrote {CATALOG.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
