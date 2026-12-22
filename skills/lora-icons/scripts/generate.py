#!/usr/bin/env python3
"""Build, audit, and add icons for the lora-icons skill.

The individual SVG files in assets/lora-icons/ are the source of truth.
`build` normalizes them to the fixed style rules, then regenerates
sprite.svg, preview.html, README.md, and assets/lora-icons.zip.

Stdlib only; Python 3.9+.
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "assets" / "lora-icons"
ZIP_PATH = ROOT / "assets" / "lora-icons.zip"
INDEX_PATH = ROOT / "references" / "icon-index.md"

INK = "#2b2620"
VERMILION = "#c73e2e"
CREAM = "#f7efdd"
PALETTE = {INK, VERMILION, CREAM}
LINE_STROKE_WIDTH = "1.7"
MARKER_STROKE_WIDTHS = {"2", "2.5"}
ICON_VIEWBOX = "0 0 24 24"
MARKER_VIEWBOX = "0 0 48 60"
ARROWS = {"arrow-ne", "arrow-right", "arrow-up", "arrow-down", "arrow-left"}
SIZES = (16, 20, 24)
ZIP_DATE = (2026, 12, 22, 0, 0, 0)

LINE_ROOT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    f'stroke="{INK}" stroke-width="{LINE_STROKE_WIDTH}" '
    'stroke-linecap="round" stroke-linejoin="round">'
)
MARKER_ROOT = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{MARKER_VIEWBOX}">'

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ROOT_RE = re.compile(r"<svg\b([^>]*)>(.*)</svg>\s*$", re.S)
ATTR_RE = re.compile(r'([a-zA-Z_:][\w:.-]*)="([^"]*)"')
COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,6}")


class IconError(ValueError):
    pass


def is_marker(name: str) -> bool:
    return name.startswith("marker-")


def is_brand(name: str) -> bool:
    return name.startswith("brand-")


def icon_names(pack_dir: Path = PACK_DIR) -> list[str]:
    return sorted(
        path.stem for path in pack_dir.glob("*.svg") if path.name != "sprite.svg"
    )


def split_svg(text: str) -> tuple[dict[str, str], str]:
    match = ROOT_RE.search(text.strip())
    if not match:
        raise IconError("not a single <svg>...</svg> document")
    return parse_attrs(match.group(1)), match.group(2).strip()


def parse_attrs(raw: str) -> dict[str, str]:
    return dict(ATTR_RE.findall(raw))


def normalize_svg(name: str, text: str) -> str:
    if not NAME_RE.match(name):
        raise IconError(f"invalid icon name {name!r}: use lowercase kebab-case")
    attrs, inner = split_svg(text)
    if not inner:
        raise IconError("empty SVG body")
    if is_marker(name):
        if attrs.get("viewBox") != MARKER_VIEWBOX:
            raise IconError(f"marker icons need viewBox {MARKER_VIEWBOX!r}")
        root = MARKER_ROOT
    else:
        if attrs.get("viewBox") not in (None, ICON_VIEWBOX):
            raise IconError(f"line icons need viewBox {ICON_VIEWBOX!r}")
        root = LINE_ROOT
    return f"{root}{inner}</svg>"


def validate_svg(name: str, text: str) -> list[str]:
    problems: list[str] = []
    try:
        attrs, inner = split_svg(text)
    except IconError as exc:
        return [str(exc)]
    if not inner:
        problems.append("empty SVG body")

    if is_marker(name):
        if attrs.get("viewBox") != MARKER_VIEWBOX:
            problems.append(f"marker viewBox must be {MARKER_VIEWBOX!r}")
        widths = set(re.findall(r'stroke-width="([^"]+)"', inner))
        bad_widths = widths - MARKER_STROKE_WIDTHS
        if bad_widths:
            problems.append(f"marker stroke widths must be 2 or 2.5, got {sorted(bad_widths)}")
        allowed = {INK, VERMILION, CREAM}
    else:
        if attrs.get("viewBox") != ICON_VIEWBOX:
            problems.append(f"line icon viewBox must be {ICON_VIEWBOX!r}")
        if attrs.get("stroke") != INK:
            problems.append(f"root stroke must be {INK}")
        if attrs.get("stroke-width") != LINE_STROKE_WIDTH:
            problems.append(f"root stroke-width must be {LINE_STROKE_WIDTH}")
        if attrs.get("fill") != "none":
            problems.append('root fill must be "none"')
        if attrs.get("stroke-linecap") != "round" or attrs.get("stroke-linejoin") != "round":
            problems.append("root stroke-linecap and stroke-linejoin must be round")
        if "stroke-width" in inner:
            problems.append("line icons must not override stroke-width inside the body")
        allowed = {INK} if is_brand(name) else {INK, VERMILION}

    colors = {c.lower() for c in COLOR_RE.findall(inner)}
    unknown = colors - allowed
    if unknown:
        if is_brand(name):
            problems.append(f"brand icons must be monochrome ({INK}), got {sorted(unknown)}")
        else:
            problems.append(f"colors outside the palette: {sorted(unknown)}")

    if name.startswith("arrow-") and name not in ARROWS:
        problems.append("arrows must be arrow-ne (↗) or arrow-right (→)")
    if name in ARROWS and is_marker(name):
        problems.append("arrow icons must be 24x24 line icons")
    return problems


def render_sprite(pack_dir: Path) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" fill="none" stroke="{INK}" '
        f'stroke-width="{LINE_STROKE_WIDTH}" stroke-linecap="round" stroke-linejoin="round">'
    ]
    for name in icon_names(pack_dir):
        if is_marker(name):
            continue
        text = (pack_dir / f"{name}.svg").read_text(encoding="utf-8")
        _, inner = split_svg(text)
        parts.append(f'<symbol id="{name}" viewBox="{ICON_VIEWBOX}">{inner}</symbol>')
    parts.append("</svg>")
    return "".join(parts)


def render_preview(pack_dir: Path) -> str:
    names = icon_names(pack_dir)
    figures = "".join(
        f'<figure><img src="{name}.svg" width="40"><figcaption>{name}</figcaption></figure>'
        for name in names
    )
    return (
        '<!doctype html><meta charset="utf-8"><title>Lora icons</title>'
        f'<style>body{{background:{CREAM};font-family:sans-serif;color:{INK}}}'
        "main{display:grid;grid-template-columns:repeat(auto-fill,110px);gap:18px}"
        "figure{text-align:center;margin:0}figcaption{font-size:12px;margin-top:6px}</style>"
        f"<h1>Lora icon pack ({len(names)})</h1><main>{figures}</main>"
    )


def render_readme(pack_dir: Path) -> str:
    count = len(icon_names(pack_dir))
    return (
        "# Lora icon pack\n"
        "\n"
        f"{count} SVG icons, cream/vermilion/ink hand-drawn style.\n"
        "\n"
        f"- Line icons use a 24×24 viewBox with stroke {INK} and width {LINE_STROKE_WIDTH}; "
        "vermilion accents are allowed. Recolor via stroke attribute or CSS currentColor "
        "after replacing the stroke value.\n"
        "- marker-xian.svg and marker-kagoshima.svg: 48×60 map pins, anchor bottom-center.\n"
        "- brand-*.svg: monochrome brand glyphs.\n"
        "- Open preview.html to see all.\n"
        "\n"
        'Usage: `<img src="folder.svg" width="20" alt="icon">` or inline the SVG.\n'
    )


def build_zip(pack_dir: Path, zip_path: Path) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    names = [f"{name}.svg" for name in icon_names(pack_dir)]
    names += ["sprite.svg", "preview.html", "README.md"]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for filename in sorted(names):
            info = zipfile.ZipInfo(f"lora-icons/{filename}", date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, (pack_dir / filename).read_bytes())


def normalize_pack(pack_dir: Path = PACK_DIR) -> list[str]:
    changed: list[str] = []
    for name in icon_names(pack_dir):
        path = pack_dir / f"{name}.svg"
        original = path.read_text(encoding="utf-8")
        normalized = normalize_svg(name, original)
        if normalized != original:
            path.write_text(normalized, encoding="utf-8")
            changed.append(name)
    return changed


def audit_pack(pack_dir: Path = PACK_DIR, zip_path: Path = ZIP_PATH) -> list[str]:
    problems: list[str] = []
    names = icon_names(pack_dir)
    if not names:
        return [f"no icons found in {pack_dir}"]
    for name in names:
        text = (pack_dir / f"{name}.svg").read_text(encoding="utf-8")
        for problem in validate_svg(name, text):
            problems.append(f"{name}.svg: {problem}")

    expected = {
        "sprite.svg": render_sprite(pack_dir),
        "preview.html": render_preview(pack_dir),
        "README.md": render_readme(pack_dir),
    }
    for filename, content in expected.items():
        path = pack_dir / filename
        if not path.exists():
            problems.append(f"missing generated file {filename}")
        elif path.read_text(encoding="utf-8") != content:
            problems.append(f"{filename} is out of date; run generate.py build")

    # The zip is a gitignored local export; check it only when present.
    if zip_path.exists():
        with zipfile.ZipFile(zip_path) as zf:
            zip_names = set(zf.namelist())
            wanted = {f"lora-icons/{n}.svg" for n in names}
            wanted |= {f"lora-icons/{n}" for n in ("sprite.svg", "preview.html", "README.md")}
            if zip_names != wanted:
                problems.append("zip entries do not match the icon pack; run generate.py build")
            else:
                for entry in sorted(wanted):
                    source = pack_dir / entry.split("/", 1)[1]
                    if zf.read(entry) != source.read_bytes():
                        problems.append(f"zip entry {entry} is out of date; run generate.py build")
                        break

    if INDEX_PATH.exists():
        index = INDEX_PATH.read_text(encoding="utf-8")
        missing = [name for name in names if f"`{name}`" not in index]
        if missing:
            print(f"warning: not in references/icon-index.md: {', '.join(missing)}")
    return problems


def build(pack_dir: Path = PACK_DIR, zip_path: Path = ZIP_PATH) -> None:
    changed = normalize_pack(pack_dir)
    (pack_dir / "sprite.svg").write_text(render_sprite(pack_dir), encoding="utf-8")
    (pack_dir / "preview.html").write_text(render_preview(pack_dir), encoding="utf-8")
    (pack_dir / "README.md").write_text(render_readme(pack_dir), encoding="utf-8")
    build_zip(pack_dir, zip_path)
    names = icon_names(pack_dir)
    markers = sum(1 for n in names if is_marker(n))
    brands = sum(1 for n in names if is_brand(n))
    print(
        f"built {len(names)} icons ({len(names) - markers} line/brand, {markers} marker, "
        f"{brands} brand) -> sprite.svg, preview.html, README.md, {zip_path.name}"
    )
    if changed:
        print(f"normalized: {', '.join(changed)}")


def add_icon(source: Path, name: str | None = None) -> None:
    if not source.is_file():
        raise IconError(f"source SVG not found: {source}")
    icon_name = name or source.stem
    text = normalize_svg(icon_name, source.read_text(encoding="utf-8"))
    problems = validate_svg(icon_name, text)
    if problems:
        raise IconError("; ".join(problems))
    target = PACK_DIR / f"{icon_name}.svg"
    target.write_text(text, encoding="utf-8")
    print(f"added {target.relative_to(ROOT)}")
    build(PACK_DIR, ZIP_PATH)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="normalize icons and regenerate sprite, preview, README, zip")
    sub.add_parser("audit", help="check icon style rules and generated files without writing")
    add = sub.add_parser("add", help="add an SVG icon by path, then rebuild")
    add.add_argument("source", type=Path, help="path to the new SVG file")
    add.add_argument("--name", default=None, help="icon name (default: source filename stem)")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    pack_dir = root / "assets" / "lora-icons"
    zip_path = root / "assets" / "lora-icons.zip"
    index_path = root / "references" / "icon-index.md"

    global PACK_DIR, ZIP_PATH, INDEX_PATH
    PACK_DIR, ZIP_PATH, INDEX_PATH = pack_dir, zip_path, index_path

    try:
        if args.command == "build":
            build(pack_dir, zip_path)
            problems = audit_pack(pack_dir, zip_path)
            if problems:
                for problem in problems:
                    print(f"error: {problem}", file=sys.stderr)
                return 1
            return 0
        if args.command == "audit":
            problems = audit_pack(pack_dir, zip_path)
            if problems:
                for problem in problems:
                    print(f"error: {problem}", file=sys.stderr)
                return 1
            print(f"audit passed: {len(icon_names(pack_dir))} icons")
            return 0
        if args.command == "add":
            add_icon(args.source, args.name)
            problems = audit_pack(pack_dir, zip_path)
            if problems:
                for problem in problems:
                    print(f"error: {problem}", file=sys.stderr)
                return 1
            return 0
    except IconError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
