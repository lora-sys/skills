from __future__ import annotations

import csv
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from functools import partial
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


def check_table(path: Path, schema: Path, report: Callable) -> None:
    from frictionless import FrictionlessException, Resource, Schema

    columns = {col["name"]: col for col in json.loads(schema.read_text(encoding="utf-8"))["columns"]}
    with path.open(encoding="utf-8", newline="") as handle:
        header = next(csv.reader(handle), [])
    fields = [
        {"name": col["name"], "type": col["type"],
         "constraints": {key: col[key] for key in ("required", "enum") if key in col}}
        for col in (columns[name] for name in header if name in columns)
    ]
    try:
        table = Resource(path.name, basepath=str(path.parent), schema=Schema.from_descriptor({"fields": fields}))
        result = table.validate()
    except FrictionlessException as exc:
        raise ValueError(str(exc)) from exc
    for row, column, message in result.flatten(["rowNumber", "fieldNumber", "message"]):
        report(path, "table-schema", "error", message, line=row, column=column)
    for error in result.errors:
        report(path, "table-schema", "error", error.message)


def audit(root: Path, markdown: list[Path], schemas: dict[Path, Path], strict: bool, emit: Callable) -> dict[str, dict[str, Any]]:
    tools: dict[str, dict[str, Any]] = {}

    def missing(name: str) -> None:
        if name in tools:
            return
        message = f"{name} is not installed"
        tools[name] = {"status": "skipped", "reason": message}
        if strict:
            emit(Path("."), "tool.missing", "error", message, tool=name)

    if markdown:
        for name, command, parse in (
            ("markdownlint", ["node", str(MARKDOWN_BIN), "--config", str(SKILL / ".markdownlint-cli2.jsonc")], markdownlint),
            ("vale", ["vale", "--config", str(SKILL / "vale.ini"), "--output=JSON"], vale),
            ("lychee", ["lychee", "--offline", "--format", "json", "--no-progress", "--root-dir", str(root)], lychee),
        ):
            if not shutil.which(command[0]) or (name == "markdownlint" and not MARKDOWN_BIN.is_file()):
                missing(name)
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

    for path, schema in schemas.items():
        name = "frictionless" if path.suffix.lower() == ".csv" else "check-jsonschema"
        if importlib.util.find_spec(name.replace("-", "_")) is None:
            missing(name)
            continue
        tools.setdefault(name, {"status": "ran"})
        try:
            if name == "frictionless":
                check_table(path, schema, partial(emit, tool=name))
                continue
            proc = subprocess.run([sys.executable, "-m", "check_jsonschema", "--schemafile", str(schema), str(path)],
                                  cwd=root, capture_output=True, text=True, check=False)
            if proc.returncode == 1:
                emit(path, "schema", "error", proc.stdout.strip() or proc.stderr.strip(), tool=name)
            elif proc.returncode:
                raise ValueError(proc.stderr.strip() or f"{name} exited {proc.returncode}")
        except (OSError, ValueError, ImportError, csv.Error) as exc:
            tools[name] = {"status": "failed"}
            emit(path, "tool.failed", "error", f"{name}: {exc}", tool=name)
    return tools
