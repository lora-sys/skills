#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__:
    from .skill_audit import route_fragments
else:
    from skill_audit import route_fragments


def audit(root: Path) -> list[str]:
    mode = root / "skills" / "lora-mode"
    surfaces = [
        mode / "SKILL.md",
        mode / "references" / "routing-matrix.md",
        mode / "references" / "engineering-principles.md",
    ]
    routed = {
        name
        for path in surfaces
        for _, target in route_fragments(path.read_text(encoding="utf-8"))
        for name in re.findall(r"(?:^|→)\s*`?skill:([a-z0-9-]+)(?![\w-])", target)
    }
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
