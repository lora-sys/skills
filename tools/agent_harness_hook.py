#!/usr/bin/env python3
"""Claude Code Stop hook: surface repeated failures to the documentation loop.

This script is not installed by the repository. It reads the authoritative
English section from an installed `code-cleanup.md` and is bounded to two
blocks per session.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import governance_ledger as ledger  # noqa: E402

PROMPT_SHA = "134b670f3199408fccba30269cd76f453a46fa7e636c8b50410235905cf3b634"
MAX_BLOCKS = 2
PROMPT_RE = re.compile(r"```text\n(.*?)\n```", re.DOTALL)


def candidates(cwd: Path) -> list[Path]:
    return [
        Path.home() / ".claude" / "skills" / "lora-mode" / "playbooks" / "code-cleanup.md",
        cwd / "skills" / "lora-mode" / "playbooks" / "code-cleanup.md",
    ]


def extract_prompt(cwd: Path) -> tuple[Path, str] | None:
    for path in candidates(cwd):
        if not path.is_file():
            continue
        match = PROMPT_RE.search(path.read_text(encoding="utf-8"))
        if match is None:
            continue
        prompt = match.group(1)
        if hashlib.sha256(prompt.encode()).hexdigest() != PROMPT_SHA:
            continue
        return path, prompt
    return None


def decide(payload: dict[str, Any]) -> dict[str, str] | None:
    if payload.get("stop_hook_active"):
        return None
    cwd = Path(payload.get("cwd") or os.getcwd())
    session_id = str(payload.get("session_id") or "unknown")
    db = Path(payload["ledger"]) if payload.get("ledger") else ledger.default_db(cwd)
    if not db.is_file():
        return None
    connection = ledger.connect(db)
    try:
        pending = ledger.pending(connection, 20)
        if not pending:
            return None
        if ledger.blocks_for(connection, session_id) >= MAX_BLOCKS:
            return None
        found = extract_prompt(cwd)
        if found is None:
            return None
        path, prompt = found
        ledger.add_block(connection, session_id)
    finally:
        connection.close()
    signatures = ", ".join(item["signature"] for item in pending)
    reason = (
        f"Documentation governance has {len(pending)} repeated failure signature(s): "
        f"{signatures}. Read the authoritative section in {path} and decide whether to "
        f"enter the documentation loop. Do not create another copy.\n\n{prompt}"
    )
    return {"decision": "block", "reason": reason}


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    result = decide(payload)
    if result is not None:
        print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
