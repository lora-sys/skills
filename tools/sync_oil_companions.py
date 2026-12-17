#!/usr/bin/env python3
from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPANIONS = ("oil-ux", "oil-motion-effect")


def tree_diff(source: Path, target: Path) -> list[str]:
    differences: list[str] = []
    if not target.exists():
        return [str(target)]
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        destination = target / relative
        if not destination.exists() or not filecmp.cmp(path, destination, shallow=False):
            differences.append(str(relative))
    for path in sorted(target.rglob("*")):
        if path.is_file() and not (source / path.relative_to(target)).exists():
            differences.append("extra:" + str(path.relative_to(target)))
    return differences


def apply_overlay(root: Path, name: str, target: Path) -> None:
    overlay = root / "tools/oil-overlays" / name
    intro = (overlay / "skill-intro.md").read_text(encoding="utf-8").strip()
    skill_md = target / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    if intro not in text:
        lines = text.splitlines()
        for index, line in enumerate(lines):
            if line.startswith("# "):
                lines.insert(index + 1, "")
                lines.insert(index + 2, intro)
                break
        skill_md.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    reference = overlay / "references/lora-integration.md"
    if reference.exists():
        destination = target / "references/lora-integration.md"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(reference, destination)


def sync(root: Path, apply: bool) -> int:
    failed = False
    for name in COMPANIONS:
        source = root / "skills/oil-ui/skills" / name
        target = root / "skills" / name
        if not source.is_dir():
            print(f"error: missing upstream companion {source}", file=sys.stderr)
            failed = True
            continue
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            expected = Path(tmp) / name
            shutil.copytree(source, expected)
            apply_overlay(root, name, expected)
            differences = tree_diff(expected, target)
            if not apply:
                print(f"{name}: {'ok' if not differences else 'drift'}")
                for difference in differences[:20]:
                    print(f"  {difference}")
                failed = failed or bool(differences)
                continue
            if target.exists():
                shutil.rmtree(target)
            shutil.move(str(expected), str(target))
            print(f"{name}: synced from oil-ui with Lora overlay")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Write synced companions; default is check mode")
    args = parser.parse_args()
    return sync(ROOT, args.apply)


if __name__ == "__main__":
    raise SystemExit(main())
