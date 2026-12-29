from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

SKILL = Path(__file__).resolve().parents[1]
# Installers can copy the .bin symlink as a file, breaking its relative imports.
MARKDOWN_BIN = SKILL / "node_modules/markdownlint-cli2/markdownlint-cli2-bin.mjs"


def markdownlint(proc: subprocess.CompletedProcess[str], report: Callable) -> None:
    for line in (proc.stdout + "\n" + proc.stderr).splitlines():
        match = re.match(r"(.+?):(\d+)(?::(\d+))?\s+(error|warning)\s+(\S+)\s+(.+)", line)
        if match:
            report((SKILL / match[1]).resolve(), match[5], match[4], match[6],
                   line=int(match[2]), column=int(match[3]) if match[3] else None)


def vale(proc: subprocess.CompletedProcess[str], report: Callable) -> None:
    for file, items in json.loads(proc.stdout).items():
        for item in items:
            report((SKILL / file).resolve(), item["Check"], item["Severity"], item["Message"],
                   line=item.get("Line"), column=item.get("Span", [None])[0])


def lychee(proc: subprocess.CompletedProcess[str], report: Callable) -> None:
    payload = json.loads(proc.stdout)
    for file, failures in payload.get("error_map", {}).items():
        for item in failures:
            span = item.get("span") or {}
            report(Path(file), "link", "error", item["url"], line=span.get("line"), column=span.get("column"))


def audit(root: Path, markdown: list[Path], strict: bool, emit: Callable) -> dict[str, dict[str, Any]]:
    tools: dict[str, dict[str, Any]] = {}
    if not markdown:
        return tools
    for name, command, parse in (
        ("markdownlint", ["node", str(MARKDOWN_BIN), "--config", str(SKILL / ".markdownlint-cli2.jsonc")], markdownlint),
        ("vale", ["vale", "--config", str(SKILL / "vale.ini"), "--output=JSON"], vale),
        ("lychee", ["lychee", "--offline", "--format", "json", "--no-progress", "--root-dir", str(root)], lychee),
    ):
        if not shutil.which(command[0]) or (name == "markdownlint" and not MARKDOWN_BIN.is_file()):
            message = f"{name} is not installed"
            tools[name] = {"status": "skipped", "reason": message}
            if strict:
                emit(Path("."), "tool.missing", "error", message, tool=name)
            continue
        has_error = False

        def report(path: Path, rule: str, severity: str, message: str, **location: int | None) -> None:
            nonlocal has_error
            has_error |= severity == "error"
            suggestion = message if re.match(r"^(Use|Avoid|Remove|Replace|Add|Keep|Turn)\b", message) else ""
            emit((root / path).resolve(), rule, severity, message, tool=name, reason=message, suggestion=suggestion, **location)

        try:
            proc = subprocess.run([*command, *map(str, markdown)], cwd=root if name == "lychee" else SKILL,
                                  capture_output=True, text=True, check=False)
            tools[name] = {"status": "ran", "exit_code": proc.returncode}
            parse(proc, report)
            if proc.returncode and not has_error:
                raise ValueError(proc.stderr.strip() or f"{name} exited {proc.returncode}")
        except (OSError, ValueError, KeyError, AttributeError, TypeError, IndexError) as exc:
            tools[name] = {"status": "failed"}
            emit(Path("."), "tool.failed", "error", f"{name}: {exc}", tool=name)
    return tools
