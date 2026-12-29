#!/usr/bin/env python3
"""Require every packaged skill to have an explicit Lora route."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def audit(root: Path) -> list[str]:
    mode = root / "skills" / "lora-mode"
    surfaces = [
        mode / "SKILL.md",
        mode / "references" / "routing-matrix.md",
        mode / "references" / "engineering-principles.md",
    ]
    text = "\n".join(path.read_text(encoding="utf-8") for path in surfaces)
    routed = set(re.findall(r"(?<![\w-])skill:([a-z0-9-]+)(?![\w-])", text))
    for name in re.findall(r"`references/([a-z0-9-]+)\.md`", text):
        if (mode / "references" / f"{name}.md").is_file():
            routed.add(name)
    return [
        str(path.parent.relative_to(root))
        for path in sorted((root / "skills").glob("*/SKILL.md"))
        if path.parent.name != "lora-mode" and path.parent.name not in routed
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    missing = audit(args.root)
    for path in missing:
        print(f"error: no Lora route for {path}")
    print(f"{len(missing)} error(s)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
