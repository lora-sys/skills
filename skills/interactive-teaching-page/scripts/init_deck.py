#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "assets" / "base-shell.html"


def default_out(title: str) -> str:
    normalized = unicodedata.normalize("NFKC", title).lower()
    slug = re.sub(r"\W+", "-", normalized).strip("-")
    return f"teaching-deck-{slug}.html" if slug else "teaching-deck.html"


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a standalone teaching HTML deck.")
    parser.add_argument("--title", required=True, help="Deck title; also seeds the default output filename.")
    parser.add_argument("--out", help="New HTML path. Defaults to teaching-deck-<slug>.html. Existing files are never overwritten.")
    args = parser.parse_args()

    text = BASE.read_text(encoding="utf-8").replace("{{TITLE}}", args.title)
    out = Path(args.out) if args.out else Path(default_out(args.title))
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with out.open("x", encoding="utf-8") as target:
            target.write(text)
    except FileExistsError:
        parser.error(f"{out} already exists; specify another --out path")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
