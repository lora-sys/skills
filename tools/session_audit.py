#!/usr/bin/env python3
"""Read-only audit of local agent session stores.

The audit answers three separate questions for each harness:

1. Was the skill metadata visible in the session?
2. Did the agent call the skill or read its files in the same task turn?
3. Is there evidence that a workflow step actually ran?

It never writes to a session store. The JSON and Markdown reports contain
aggregates, hashed session identifiers, and date buckets only. Raw prompts are
not copied into either report.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

PARSER_VERSION = "1"
SKILLS = ("lora-mode", "debug")
SKILL_PATH_RE = re.compile(
    r"skills/(?P<skill>[a-z0-9][a-z0-9-]*)/(?:SKILL\.md|playbooks/[A-Za-z0-9_./-]+\.md|references/[A-Za-z0-9_./-]+\.md)"
)
PLAYBOOK_RE = re.compile(r"playbooks/(?P<name>[a-z0-9][a-z0-9-]*)\.md")
SKILL_TOKEN_RE = re.compile(r"skill:(?P<skill>[a-z0-9][a-z0-9-]*)")

# Broad keyword candidates, not ground truth. The report states this limit.
LORA_HINT_RE = re.compile(
    r"(页面|前端|组件|界面|布局|样式|动效|web|Web|UI|bug|报错|崩溃|异常|失败|重构|"
    r"清理|治理|规范|文档|skill|技能|PR|Issue|发布|部署|测试|调研|调查|排查|"
    r"为什么|新增|实现|功能|优化|修复|review)"
)
DEBUG_HINT_RE = re.compile(
    r"(bug|报错|错误|崩溃|异常|失败|不工作|性能|卡死|修复|排查|根因|怎么回事|为什么)"
)

INJECTION_PREFIXES = (
    "<system-reminder>",
    "<skills_instructions>",
    "<multi_agent",
    "<t3_code",
    "<INSTRUCTIONS>",
    "# AGENTS.md instructions",
    "Caveat:",
    "This session is being continued",
    "[Request interrupted",
    "The user opened the file",
)
AUTOMATED_PREFIXES = (
    "[T3 Code:",
    "<task-notification>",
    "[Automated",
    "[Scheduled",
)
CONTINUATION_RE = re.compile(
    r"^(继续|接着|继续做|继续吧|继续完成|go on|continue|keep going|好[，,]?继续|可以[，,]?继续)",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------


def read_jsonl(path: Path) -> Iterator[tuple[int, dict[str, Any] | None]]:
    """Yield (line_number, record) pairs; a malformed line yields None."""

    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                yield number, None
                continue
            if isinstance(value, dict):
                yield number, value
            else:
                yield number, None


def text_parts(content: Any) -> str:
    """Extract text from a string or a list of message content blocks."""

    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    chunks: list[str] = []
    for block in content:
        if not isinstance(block, dict):
            continue
        if block.get("type") in {"text", "input_text", "output_text"}:
            value = block.get("text")
            if isinstance(value, str):
                chunks.append(value)
    return "\n".join(chunks)


def flatten_strings(value: Any) -> Iterator[str]:
    """Yield every string inside a JSON-like value."""

    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from flatten_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from flatten_strings(item)


def classify_user_text(text: str) -> str:
    """Return task, continuation, automated, or injected."""

    stripped = text.strip()
    if not stripped:
        return "empty"
    if stripped.startswith(INJECTION_PREFIXES):
        return "injected"
    if stripped.startswith(AUTOMATED_PREFIXES):
        return "automated"
    if len(stripped) <= 40 and CONTINUATION_RE.match(stripped):
        return "continuation"
    return "task"


def parse_timestamp(value: Any) -> datetime | None:
    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds > 1e12:
            seconds /= 1000.0
        try:
            return datetime.fromtimestamp(seconds, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    return None


def iso(value: datetime | None) -> str | None:
    return value.isoformat().replace("+00:00", "Z") if value else None


def session_hash(store: str, session_id: str) -> str:
    return hashlib.sha256(f"{store}:{session_id}".encode("utf-8")).hexdigest()[:12]


def skill_names_from_strings(strings: Iterable[str]) -> tuple[set[str], set[str]]:
    """Return (skill files referenced, playbooks referenced)."""

    skills: set[str] = set()
    playbooks: set[str] = set()
    for value in strings:
        for match in SKILL_PATH_RE.finditer(value):
            skills.add(match.group("skill"))
        for match in PLAYBOOK_RE.finditer(value):
            playbooks.add(match.group("name"))
        for match in SKILL_TOKEN_RE.finditer(value):
            skills.add(match.group("skill"))
    return skills, playbooks


# ---------------------------------------------------------------------------
# Normalized model
# ---------------------------------------------------------------------------


@dataclass
class Item:
    kind: str  # task | continuation | automated | injected | assistant | tool | system
    text: str = ""
    timestamp: datetime | None = None
    tool: str | None = None
    tool_input: Any = None


@dataclass
class Turn:
    index: int
    kind: str
    text: str
    timestamp: datetime | None
    assistant_text: bool = False
    work_tools: int = 0
    skill_calls: set[str] = field(default_factory=set)
    file_opens: set[str] = field(default_factory=set)
    playbooks: set[str] = field(default_factory=set)

    @property
    def expected_lora(self) -> bool:
        return bool(LORA_HINT_RE.search(self.text))

    @property
    def expected_debug(self) -> bool:
        return bool(DEBUG_HINT_RE.search(self.text))

    def triggered(self, skill: str) -> bool:
        return skill in self.skill_calls or skill in self.file_opens


@dataclass
class Session:
    store: str
    session_id: str
    source: str
    records: int = 0
    malformed: int = 0
    metadata_exposed: bool | None = None
    items: list[Item] = field(default_factory=list)
    turns: list[Turn] = field(default_factory=list)
    first_ts: datetime | None = None
    last_ts: datetime | None = None

    def finalize(self) -> "Session":
        self.turns = build_turns(self.items)
        timestamps = [item.timestamp for item in self.items if item.timestamp]
        if timestamps:
            self.first_ts = min(timestamps)
            self.last_ts = max(timestamps)
        return self


def classify_tool(tool: str | None, tool_input: Any) -> tuple[set[str], set[str], bool]:
    """Return (skill calls, skill files referenced, is_work_tool)."""

    name = (tool or "").lower()
    calls: set[str] = set()
    opens: set[str] = set()
    strings = list(flatten_strings(tool_input))

    if name == "skill":
        for value in strings:
            token = value.strip()
            if token.startswith("skill:"):
                token = token[6:]
            for skill in SKILLS:
                if token == skill or token.startswith(f"{skill}:"):
                    calls.add(skill)
    else:
        skills, _ = skill_names_from_strings(strings)
        opens |= skills & set(SKILLS)

    return calls, opens, bool(name) and name != "skill"


def build_turns(items: list[Item]) -> list[Turn]:
    turns: list[Turn] = []
    current: Turn | None = None
    for item in items:
        if item.kind in {"task", "continuation", "automated"}:
            current = Turn(
                index=len(turns),
                kind=item.kind,
                text=item.text,
                timestamp=item.timestamp,
            )
            turns.append(current)
        elif item.kind == "assistant":
            if current is not None and item.text.strip():
                current.assistant_text = True
        elif item.kind == "tool" and current is not None:
            calls, opens, is_work = classify_tool(item.tool, item.tool_input)
            current.skill_calls |= calls
            current.file_opens |= opens
            if is_work:
                current.work_tools += 1
            _, playbooks = skill_names_from_strings(flatten_strings(item.tool_input))
            current.playbooks |= playbooks
    return turns


# ---------------------------------------------------------------------------
# Adapters
# ---------------------------------------------------------------------------


def parse_claude(path: Path, store: str = "claude") -> Session:
    session = Session(store=store, session_id=path.stem, source=path.name)
    metadata_seen = False
    for _, record in read_jsonl(path):
        if record is None:
            session.malformed += 1
            continue
        session.records += 1
        if record.get("isSidechain") is True:
            continue
        record_type = record.get("type")
        if record_type == "attachment":
            attachment = record.get("attachment") or {}
            if attachment.get("type") == "skill_listing":
                metadata_seen = True
                names = attachment.get("names") or []
                if any(name in names for name in SKILLS):
                    session.metadata_exposed = True
            continue
        message = record.get("message") if isinstance(record.get("message"), dict) else {}
        timestamp = parse_timestamp(record.get("timestamp"))
        if record_type == "user":
            if record.get("isCompactSummary") is True:
                session.items.append(Item("injected", timestamp=timestamp))
                continue
            content = message.get("content")
            if isinstance(content, list) and any(
                isinstance(block, dict) and block.get("type") == "tool_result"
                for block in content
            ):
                continue
            text = text_parts(content)
            kind = classify_user_text(text)
            if kind in {"task", "continuation", "automated", "injected"}:
                session.items.append(Item(kind, text=text, timestamp=timestamp))
        elif record_type == "assistant":
            for block in message.get("content") or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    session.items.append(
                        Item(
                            "tool",
                            timestamp=timestamp,
                            tool=block.get("name"),
                            tool_input=block.get("input"),
                        )
                    )
                elif block.get("type") == "text":
                    session.items.append(
                        Item("assistant", text=block.get("text", ""), timestamp=timestamp)
                    )
    if metadata_seen and session.metadata_exposed is None:
        session.metadata_exposed = False
    return session.finalize()


def parse_codex(path: Path, store: str = "codex") -> Session:
    session = Session(store=store, session_id=path.stem, source=path.name)
    metadata_seen = False
    for _, record in read_jsonl(path):
        if record is None:
            session.malformed += 1
            continue
        session.records += 1
        record_type = record.get("type")
        payload = record.get("payload") if isinstance(record.get("payload"), dict) else {}
        timestamp = parse_timestamp(record.get("timestamp"))
        if record_type == "session_meta":
            session.session_id = payload.get("session_id") or payload.get("id") or session.session_id
            continue
        if record_type != "response_item":
            # event_msg duplicates response_item content; counting it twice would
            # inflate every metric.
            continue
        item_type = payload.get("type")
        if item_type == "message":
            role = payload.get("role")
            text = text_parts(payload.get("content"))
            if role == "user":
                kind = classify_user_text(text)
                if kind in {"task", "continuation", "automated", "injected"}:
                    session.items.append(Item(kind, text=text, timestamp=timestamp))
            elif role == "developer":
                metadata_seen = metadata_seen or "<skills_instructions>" in text
                session.items.append(Item("system", text=text, timestamp=timestamp))
            elif role == "assistant":
                session.items.append(Item("assistant", text=text, timestamp=timestamp))
        elif item_type in {"custom_tool_call", "function_call"}:
            session.items.append(
                Item(
                    "tool",
                    timestamp=timestamp,
                    tool=payload.get("name"),
                    tool_input=payload.get("input") or payload.get("arguments"),
                )
            )
    if metadata_seen:
        session.metadata_exposed = any(
            "lora-mode" in item.text for item in session.items if item.kind == "system"
        )
    return session.finalize()


def parse_pi(path: Path, store: str = "pi") -> Session:
    session = Session(store=store, session_id=path.stem, source=path.name)
    for _, record in read_jsonl(path):
        if record is None:
            session.malformed += 1
            continue
        session.records += 1
        record_type = record.get("type")
        timestamp = parse_timestamp(record.get("timestamp"))
        if record_type == "session":
            session.session_id = record.get("id") or session.session_id
            continue
        if record_type != "message":
            continue
        message = record.get("message") if isinstance(record.get("message"), dict) else {}
        role = message.get("role")
        content = message.get("content")
        if role == "user":
            kind = classify_user_text(text_parts(content))
            if kind in {"task", "continuation", "automated", "injected"}:
                session.items.append(Item(kind, text=text_parts(content), timestamp=timestamp))
        elif role == "system":
            text = text_parts(content) or json.dumps(message.get("sections", ""), ensure_ascii=False)
            session.items.append(Item("system", text=text, timestamp=timestamp))
        elif role == "assistant":
            for block in content or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") in {"toolCall", "tool_use", "tool_call"}:
                    session.items.append(
                        Item(
                            "tool",
                            timestamp=timestamp,
                            tool=block.get("name"),
                            tool_input=block.get("arguments") or block.get("input"),
                        )
                    )
                elif block.get("type") == "text":
                    session.items.append(
                        Item("assistant", text=block.get("text", ""), timestamp=timestamp)
                    )
    if any(item.kind == "system" and "lora-mode" in item.text for item in session.items):
        session.metadata_exposed = True
    elif any(item.kind == "system" for item in session.items):
        session.metadata_exposed = False
    return session.finalize()


def parse_opencode(path: Path, store: str = "opencode") -> list[Session]:
    uri = f"file:{path}?mode=ro"
    sessions: list[Session] = []
    with sqlite3.connect(uri, uri=True) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "select id, time_created, time_updated from session_v2 order by time_created"
        ).fetchall()
        for row in rows:
            session = Session(store=store, session_id=row["id"], source=path.name)
            messages = connection.execute(
                "select id, time_created, data from message where session_id = ? order by time_created",
                (row["id"],),
            ).fetchall()
            parts = connection.execute(
                "select message_id, data from part where session_id = ? order by time_created",
                (row["id"],),
            ).fetchall()
            parts_by_message: dict[str, list[dict[str, Any]]] = {}
            for part in parts:
                try:
                    data = json.loads(part["data"])
                except (TypeError, json.JSONDecodeError):
                    session.malformed += 1
                    continue
                parts_by_message.setdefault(part["message_id"], []).append(data)
            for message in messages:
                session.records += 1
                try:
                    data = json.loads(message["data"])
                except (TypeError, json.JSONDecodeError):
                    session.malformed += 1
                    continue
                role = data.get("role")
                timestamp = parse_timestamp(message["time_created"])
                blocks = parts_by_message.get(message["id"], [])
                if role == "user":
                    text = "\n".join(
                        block.get("text", "")
                        for block in blocks
                        if block.get("type") == "text"
                    )
                    kind = classify_user_text(text)
                    if kind in {"task", "continuation", "automated", "injected"}:
                        session.items.append(Item(kind, text=text, timestamp=timestamp))
                elif role == "assistant":
                    for block in blocks:
                        if block.get("type") == "text":
                            session.items.append(
                                Item("assistant", text=block.get("text", ""), timestamp=timestamp)
                            )
                        elif block.get("type") == "tool":
                            session.items.append(
                                Item(
                                    "tool",
                                    timestamp=timestamp,
                                    tool=block.get("tool"),
                                    tool_input=(block.get("state") or {}).get("input"),
                                )
                            )
            sessions.append(session.finalize())
    return sessions


def orca_index(path: Path) -> dict[str, Any]:
    """Read Orca's provider index without counting it as a second session."""

    result: dict[str, Any] = {
        "records": 0,
        "with_handle": 0,
        "providers": Counter(),
        "session_ids": [],
        "created": [],
    }
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as connection:
        for (raw,) in connection.execute("select record_json from agent_session_records"):
            try:
                record = json.loads(raw)
            except json.JSONDecodeError:
                continue
            result["records"] += 1
            result["providers"][record.get("provider") or "unknown"] += 1
            created = parse_timestamp(record.get("createdAt"))
            if created:
                result["created"].append(created)
            handles = []
            for link in record.get("providerHandleChain") or []:
                handle = link.get("handle") if isinstance(link, dict) else None
                if isinstance(handle, dict) and handle.get("sessionId"):
                    handles.append(handle["sessionId"])
            if handles:
                result["with_handle"] += 1
                result["session_ids"].extend(handles)
    return result


def unsupported_store(adapter: str, root: Path, reason: str) -> dict[str, Any]:
    count = 0
    if root.is_file() and root.suffix in {".db", ".sqlite"}:
        try:
            with sqlite3.connect(f"file:{root}?mode=ro", uri=True) as connection:
                tables = [
                    row[0]
                    for row in connection.execute(
                        "select name from sqlite_master where type='table'"
                    )
                ]
                if "tasks" in tables:
                    count = connection.execute("select count(*) from tasks").fetchone()[0]
                elif tables:
                    count = connection.execute(
                        f"select count(*) from {tables[0]}"
                    ).fetchone()[0]
        except sqlite3.Error:
            count = 0
    elif root.is_dir():
        count = sum(1 for _ in root.rglob("*.db"))
    return {"adapter": adapter, "root": root, "reason": reason, "records": count}


# ---------------------------------------------------------------------------
# Aggregation and reporting
# ---------------------------------------------------------------------------


@dataclass
class StoreStats:
    name: str
    adapter: str
    root_label: str
    sessions: int = 0
    records: int = 0
    malformed: int = 0
    duplicates: int = 0
    task_turns: int = 0
    continuation_turns: int = 0
    automated_turns: int = 0
    injected_items: int = 0
    metadata_exposed: str = "unknown"
    expected: Counter = field(default_factory=Counter)
    skill_calls: Counter = field(default_factory=Counter)
    file_opens: Counter = field(default_factory=Counter)
    triggered: Counter = field(default_factory=Counter)
    playbooks: Counter = field(default_factory=Counter)
    first_ts: datetime | None = None
    last_ts: datetime | None = None
    unsupported_reason: str | None = None
    index_records: int = 0
    resolved_to_native: int = 0
    unresolved_index: int = 0

    def add_session(self, session: Session) -> None:
        self.sessions += 1
        self.records += session.records
        self.malformed += session.malformed
        if session.metadata_exposed is True:
            self.metadata_exposed = "yes"
        elif session.metadata_exposed is False and self.metadata_exposed == "unknown":
            self.metadata_exposed = "no"
        self.injected_items += sum(1 for item in session.items if item.kind == "injected")
        for turn in session.turns:
            if turn.kind == "continuation":
                self.continuation_turns += 1
                continue
            if turn.kind == "automated":
                self.automated_turns += 1
                continue
            if turn.kind != "task":
                continue
            self.task_turns += 1
            for skill in SKILLS:
                expected = (
                    turn.expected_lora if skill == "lora-mode" else turn.expected_debug
                )
                if not expected:
                    continue
                self.expected[skill] += 1
                if skill in turn.skill_calls:
                    self.skill_calls[skill] += 1
                if skill in turn.file_opens:
                    self.file_opens[skill] += 1
                if turn.triggered(skill):
                    self.triggered[skill] += 1
                self.playbooks.update(turn.playbooks)
        timestamps = [ts for ts in (session.first_ts, session.last_ts) if ts]
        if timestamps:
            self.first_ts = min([self.first_ts, *timestamps]) if self.first_ts else min(timestamps)
            self.last_ts = max([self.last_ts, *timestamps]) if self.last_ts else max(timestamps)


def empty_stats(name: str, adapter: str, root_label: str) -> StoreStats:
    return StoreStats(name=name, adapter=adapter, root_label=root_label)


def load_sources(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    stores = data.get("stores")
    if not isinstance(stores, list):
        raise ValueError(f"{path}: stores must be a list")
    return stores


def expand_root(value: str) -> Path:
    return Path(value).expanduser()


def iter_files(root: Path, pattern: str, since: date | None, max_bytes: int) -> Iterator[Path]:
    if not root.exists():
        return
    for path in sorted(root.rglob(pattern)):
        if not path.is_file():
            continue
        if max_bytes and path.stat().st_size > max_bytes:
            continue
        if since:
            modified = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).date()
            if modified < since:
                continue
        yield path


def in_window(session: Session, since: date | None, until: date | None) -> bool:
    if since and session.last_ts and session.last_ts.date() < since:
        return False
    if until and session.first_ts and session.first_ts.date() > until:
        return False
    return True


def audit(sources: list[dict[str, Any]], since: date | None, until: date | None,
          max_bytes: int, selected: set[str] | None) -> tuple[list[StoreStats], dict[str, Any]]:
    stats_by_name: dict[str, StoreStats] = {}
    sessions_by_store: dict[str, list[Session]] = {}
    seen: set[tuple[str, str]] = set()
    native_ids: set[str] = set()
    orca: dict[str, Any] | None = None
    unsupported: list[dict[str, Any]] = []

    for source in sources:
        name = source["name"]
        if selected and name not in selected:
            continue
        adapter = source["adapter"]
        root = expand_root(source["root"])
        label = source.get("root_label", source["root"])
        if adapter == "unsupported":
            item = unsupported_store(adapter, root, source.get("reason", ""))
            item["store"] = name
            item["root"] = label
            unsupported.append(item)
            continue
        if adapter == "orca_index":
            if root.exists():
                orca = orca_index(root)
            continue
        store = stats_by_name.get(name)
        if store is None:
            store = empty_stats(name, adapter, label)
            stats_by_name[name] = store
            sessions_by_store[name] = []
        elif label not in store.root_label.split(" + "):
            store.root_label = f"{store.root_label} + {label}"
        sessions: list[Session] = []
        if adapter == "claude_jsonl":
            for path in iter_files(root, "*.jsonl", since, max_bytes):
                sessions.append(parse_claude(path, name))
        elif adapter == "codex_jsonl":
            for path in iter_files(root, "*.jsonl", since, max_bytes):
                sessions.append(parse_codex(path, name))
        elif adapter == "pi_jsonl":
            for path in iter_files(root, "*.jsonl", since, max_bytes):
                sessions.append(parse_pi(path, name))
        elif adapter == "opencode_sqlite":
            if root.exists():
                sessions.extend(parse_opencode(root, name))
        else:
            raise ValueError(f"unknown adapter: {adapter}")

        kept = [session for session in sessions if in_window(session, since, until)]
        for session in kept:
            key = (name, session.session_id)
            if key in seen:
                store.duplicates += 1
                continue
            seen.add(key)
            store.add_session(session)
            sessions_by_store[name].append(session)
            native_ids.add(session.session_id)

    stats = [stats_by_name[name] for name in stats_by_name]

    coverage = {"orca_index": None, "unsupported": unsupported}
    if orca is not None:
        ids = set(orca["session_ids"])
        coverage["orca_index"] = {
            "records": orca["records"],
            "providers": dict(orca["providers"]),
            "without_handle": orca["records"] - orca["with_handle"],
            "resolved_to_native": len(ids & native_ids),
            "unresolved": len(ids - native_ids),
            "first_ts": iso(min(orca["created"])) if orca["created"] else None,
            "last_ts": iso(max(orca["created"])) if orca["created"] else None,
        }
    return stats, {"coverage": coverage, "sessions_by_store": sessions_by_store}


def build_regression_cases(
    stats: list[StoreStats], sessions_by_store: dict[str, list[Session]], limit: int = 5
) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for store in stats:
        sessions = sessions_by_store.get(store.name, [])
        misses: list[tuple[Session, Turn]] = []
        hits: list[tuple[Session, Turn]] = []
        for session in sessions:
            for turn in session.turns:
                if turn.kind != "task":
                    continue
                for skill in SKILLS:
                    expected = turn.expected_lora if skill == "lora-mode" else turn.expected_debug
                    if not expected:
                        continue
                    (hits if turn.triggered(skill) else misses).append((session, turn))
                    break
        if not misses:
            continue
        negative = next(
            (
                (other_session, other_turn)
                for other_session, other_turn in hits
                if other_session.session_id != misses[0][0].session_id
            ),
            hits[0] if hits else None,
        )
        session, turn = misses[0]
        case = {
            "store": store.name,
            "session": session_hash(store.name, session.session_id),
            "date": turn.timestamp.date().isoformat() if turn.timestamp else None,
            "category": "expected-skill-no-same-turn-open",
            "expected_skills": [
                skill
                for skill in SKILLS
                if (turn.expected_lora if skill == "lora-mode" else turn.expected_debug)
            ],
            "observed": {
                "skill_call": bool(turn.skill_calls),
                "file_open": bool(turn.file_opens),
                "work_tools": turn.work_tools,
                "playbooks": sorted(turn.playbooks),
            },
            "expected_behavior": "load the expected skill or one of its playbooks in the same turn",
            "negative_control": None,
        }
        if negative is not None:
            other_session, other_turn = negative
            case["negative_control"] = {
                "session": session_hash(store.name, other_session.session_id),
                "date": other_turn.timestamp.date().isoformat() if other_turn.timestamp else None,
                "triggered": sorted(
                    skill for skill in SKILLS if other_turn.triggered(skill)
                ),
            }
        cases.append(case)
        if len(cases) >= limit:
            break
    return cases


def store_payload(store: StoreStats) -> dict[str, Any]:
    return {
        "name": store.name,
        "adapter": store.adapter,
        "root": store.root_label,
        "sessions": store.sessions,
        "records": store.records,
        "malformed": store.malformed,
        "duplicates": store.duplicates,
        "task_turns": store.task_turns,
        "continuation_turns": store.continuation_turns,
        "automated_turns": store.automated_turns,
        "injected_items": store.injected_items,
        "metadata_exposed": store.metadata_exposed,
        "first_ts": iso(store.first_ts),
        "last_ts": iso(store.last_ts),
        "expected": dict(store.expected),
        "skill_calls": dict(store.skill_calls),
        "file_opens": dict(store.file_opens),
        "triggered": dict(store.triggered),
        "playbooks": dict(store.playbooks.most_common(20)),
    }


def render_markdown(payload: dict[str, Any]) -> str:
    window = payload["window"]
    lines = [
        "# Agent session audit",
        "",
        f"Generated: `{payload['generated_at']}`  ",
        f"Window: `{window['since']}` to `{window['until']}`  ",
        f"Parser: `{payload['parser_version']}`  ",
        "Mode: read-only. No session store was modified.",
        "",
        "## Coverage",
        "",
        "| Store | Adapter | Sessions | Records (dup) | Task turns | Malformed | Range | Metadata |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]
    for store in payload["stores"]:
        rng = f"{store['first_ts'] or '?'} – {store['last_ts'] or '?'}"
        lines.append(
            "| {name} | {adapter} | {sessions} | {records} ({duplicates}) | {task_turns} | {malformed} | {rng} | {meta} |".format(
                name=store["name"],
                adapter=store["adapter"],
                sessions=store["sessions"],
                records=store["records"],
                duplicates=store["duplicates"],
                task_turns=store["task_turns"],
                malformed=store["malformed"],
                rng=rng,
                meta=store["metadata_exposed"],
            )
        )
    lines += [
        "",
        "## Trigger observations",
        "",
        "| Store | lora expected | skill call | file open | any | debug expected | skill call | file open | any |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for store in payload["stores"]:
        expected = store["expected"]
        lines.append(
            "| {name} | {le} | {ls} | {lo} | {la} | {de} | {ds} | {do} | {da} |".format(
                name=store["name"],
                le=expected.get("lora-mode", 0),
                ls=store["skill_calls"].get("lora-mode", 0),
                lo=store["file_opens"].get("lora-mode", 0),
                la=store["triggered"].get("lora-mode", 0),
                de=expected.get("debug", 0),
                ds=store["skill_calls"].get("debug", 0),
                do=store["file_opens"].get("debug", 0),
                da=store["triggered"].get("debug", 0),
            )
        )
    lines += ["", "## Playbooks opened in expected lora-mode turns", ""]
    playbooks = Counter()
    for store in payload["stores"]:
        playbooks.update(store["playbooks"])
    if playbooks:
        lines += ["| Playbook | Turns |", "|---|---:|"]
        for name, count in playbooks.most_common(15):
            lines.append(f"| `{name}` | {count} |")
    else:
        lines.append("No playbook path was observed.")
    orca = payload["coverage"].get("orca_index")
    lines += ["", "## Coverage gaps", ""]
    if orca:
        lines.append(
            f"- Orca index: {orca['records']} records, "
            f"{orca['without_handle']} without a session handle, "
            f"{orca['resolved_to_native']} resolve to a native session, "
            f"{orca['unresolved']} unresolved. Index rows are not counted as sessions."
        )
    for item in payload["coverage"].get("unsupported", []):
        lines.append(
            f"- `{item.get('store', item['adapter'])}` at `{item['root']}`: {item['reason']} "
            f"({item['records']} records counted, 0 parsed)."
        )
    lines += [
        "",
        "## Regression cases",
        "",
        "Session identifiers are hashes. Prompts are not included.",
        "",
        "| Store | Session | Date | Expected | Skill call | File open | Work tools | Negative control |",
        "|---|---|---|---|---|---:|---:|---|",
    ]
    for case in payload["regression_cases"]:
        negative = case["negative_control"]
        control = (
            f"{negative['session']} ({', '.join(negative['triggered'])})"
            if negative
            else "none"
        )
        lines.append(
            "| {store} | {session} | {date} | {expected} | {call} | {open} | {tools} | {control} |".format(
                store=case["store"],
                session=case["session"],
                date=case["date"] or "?",
                expected=", ".join(case["expected_skills"]),
                call="yes" if case["observed"]["skill_call"] else "no",
                open="yes" if case["observed"]["file_open"] else "no",
                tools=case["observed"]["work_tools"],
                control=control,
            )
        )
    lines += ["", "## Definitions and limits", ""]
    for limit in payload["limits"]:
        lines.append(f"- {limit}")
    return "\n".join(lines) + "\n"


def default_output(day: date, suffix: str) -> Path:
    return Path("trace-evals") / f"session-audit-{day.strftime('%Y%m%d')}.{suffix}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", default=str(Path(__file__).with_name("session_sources.json")))
    parser.add_argument("--since", default=None, help="YYYY-MM-DD; default: 30 days ago")
    parser.add_argument("--until", default=None, help="YYYY-MM-DD; default: today")
    parser.add_argument("--store", action="append", default=None, help="limit to a store name")
    parser.add_argument("--json", default=None)
    parser.add_argument("--md", default=None)
    parser.add_argument("--max-file-mb", type=int, default=64)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    today = date.today()
    since = date.fromisoformat(args.since) if args.since else today - timedelta(days=30)
    until = date.fromisoformat(args.until) if args.until else today
    sources = load_sources(Path(args.sources))
    selected = set(args.store) if args.store else None
    stats, context = audit(sources, since, until, args.max_file_mb * 1024 * 1024, selected)
    cases = build_regression_cases(stats, context["sessions_by_store"])
    payload = {
        "schema_version": 1,
        "generated_at": iso(datetime.now(tz=timezone.utc)),
        "window": {"since": since.isoformat(), "until": until.isoformat()},
        "parser_version": PARSER_VERSION,
        "stores": [store_payload(store) for store in stats],
        "coverage": context["coverage"],
        "regression_cases": cases,
        "definitions": {
            "expected": "keyword candidate only; not a human-labelled gold set",
            "skill_call": "Skill tool call naming the skill in the same task turn",
            "file_open": "SKILL.md, playbook, reference, or skill: token referenced in the same task turn",
            "triggered": "skill_call or file_open in the same task turn",
            "task_turn": "user message that is not a continuation, injected context, or automated notice",
        },
        "limits": [
            "Keyword candidates over-count routine tasks and under-count terse tasks; they are not a gold set.",
            "Metadata exposure is yes when at least one tracked skill name appears in the harness skill listing; it is unknown where the transcript does not carry that listing.",
            "Workflow execution is represented only by playbook paths; tool order and outcome are not graded.",
            "Claude sidechains and compact summaries are excluded. Codex event_msg rows are ignored to avoid double counting response_item rows.",
            "Orca rows are an index, not a second session count. Unsupported stores are reported with zero parsed sessions.",
            "Counts are a snapshot at generation time; a running session can add records between scans.",
            "The audit reads local files only. It does not upload raw prompts or session contents.",
        ],
    }
    json_path = Path(args.json) if args.json else default_output(today, "json")
    md_path = Path(args.md) if args.md else default_output(today, "md")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(payload), encoding="utf-8")
    if not args.quiet:
        for store in stats:
            print(
                f"{store.name}: {store.sessions} sessions, {store.task_turns} task turns, "
                f"lora {store.triggered.get('lora-mode', 0)}/{store.expected.get('lora-mode', 0)}, "
                f"debug {store.triggered.get('debug', 0)}/{store.expected.get('debug', 0)}"
            )
        print(f"wrote {json_path} and {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
