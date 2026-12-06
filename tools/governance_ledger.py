#!/usr/bin/env python3
"""Record repeated agent failure signatures in a local, uncommitted ledger."""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATUSES = ("observed", "confirmed", "enforced", "verified")
COSTS = ("low", "high")


def git_common_dir(cwd: Path) -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    path = Path(result.stdout.strip())
    return path if path.is_absolute() else (cwd / path).resolve()


def default_db(cwd: Path) -> Path:
    return git_common_dir(cwd) / "agent-governance" / "ledger.sqlite"


def connect(db: Path) -> sqlite3.Connection:
    db.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 1000")
    connection.executescript(
        """
        create table if not exists events (
            event_id text primary key,
            signature text not null,
            evidence text not null,
            cost text not null check (cost in ('low', 'high')),
            status text not null check (status in ('observed', 'confirmed', 'enforced', 'verified')),
            discovered_at text not null,
            updated_at text not null,
            link text
        );
        create index if not exists events_signature on events(signature);
        create table if not exists hook_blocks (
            session_id text primary key,
            blocks integer not null
        );
        """
    )
    return connection


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def validate_evidence(evidence: str) -> None:
    if not evidence or "\n" in evidence or len(evidence) > 300:
        raise ValueError("evidence must be one line, 1-300 characters")


def record(
    connection: sqlite3.Connection,
    event_id: str,
    signature: str,
    evidence: str,
    cost: str = "low",
    link: str | None = None,
) -> dict[str, Any]:
    validate_evidence(evidence)
    if cost not in COSTS:
        raise ValueError(f"cost must be one of {COSTS}")
    stamp = now()
    connection.execute(
        """
        insert into events (event_id, signature, evidence, cost, status, discovered_at, updated_at, link)
        values (?, ?, ?, ?, 'observed', ?, ?, ?)
        on conflict(event_id) do nothing
        """,
        (event_id, signature, evidence, cost, stamp, stamp, link),
    )
    connection.commit()
    row = connection.execute("select * from events where event_id = ?", (event_id,)).fetchone()
    result = dict(row)
    result["signature_count"] = signature_count(connection, signature)
    result["needs_reflection"] = needs_reflection(connection, signature)
    return result


def signature_count(connection: sqlite3.Connection, signature: str) -> int:
    return int(
        connection.execute(
            "select count(*) from events where signature = ?", (signature,)
        ).fetchone()[0]
    )


def needs_reflection(connection: sqlite3.Connection, signature: str) -> bool:
    row = connection.execute(
        """
        select count(*) as total, max(cost = 'high') as high
        from events where signature = ? and status != 'verified'
        """,
        (signature,),
    ).fetchone()
    return bool(row["total"] >= 2 or row["high"])


def advance(connection: sqlite3.Connection, event_id: str, status: str) -> dict[str, Any]:
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    row = connection.execute("select * from events where event_id = ?", (event_id,)).fetchone()
    if row is None:
        raise ValueError(f"unknown event: {event_id}")
    current = STATUSES.index(row["status"])
    target = STATUSES.index(status)
    if target != current + 1:
        raise ValueError(f"transition must move one step: {row['status']} -> {status}")
    connection.execute(
        "update events set status = ?, updated_at = ? where event_id = ?",
        (status, now(), event_id),
    )
    connection.commit()
    return dict(
        connection.execute("select * from events where event_id = ?", (event_id,)).fetchone()
    )


def pending(connection: sqlite3.Connection, limit: int = 20) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        select signature, count(*) as total, max(cost = 'high') as high,
               min(discovered_at) as first_seen, max(updated_at) as last_seen
        from events
        where status = 'observed'
        group by signature
        having total >= 2 or high
        order by high desc, total desc, last_seen desc
        limit ?
        """,
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]


def blocks_for(connection: sqlite3.Connection, session_id: str) -> int:
    row = connection.execute(
        "select blocks from hook_blocks where session_id = ?", (session_id,)
    ).fetchone()
    return int(row["blocks"]) if row else 0


def add_block(connection: sqlite3.Connection, session_id: str) -> int:
    connection.execute(
        """
        insert into hook_blocks (session_id, blocks) values (?, 1)
        on conflict(session_id) do update set blocks = blocks + 1
        """,
        (session_id,),
    )
    connection.commit()
    return blocks_for(connection, session_id)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="Override the ledger path")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("record")
    add.add_argument("--event-id", required=True)
    add.add_argument("--signature", required=True)
    add.add_argument("--evidence", required=True, help="Path, hash, or link; not prompt text")
    add.add_argument("--cost", choices=COSTS, default="low")
    add.add_argument("--link")

    listing = sub.add_parser("list")
    listing.add_argument("--limit", type=int, default=20)

    moving = sub.add_parser("advance")
    moving.add_argument("--event-id", required=True)
    moving.add_argument("--status", choices=STATUSES, required=True)

    args = parser.parse_args()
    db = args.db or default_db(Path.cwd())
    connection = connect(db)
    try:
        if args.command == "record":
            result = record(
                connection,
                args.event_id,
                args.signature,
                args.evidence,
                args.cost,
                args.link,
            )
        elif args.command == "list":
            result = pending(connection, args.limit)
        else:
            result = advance(connection, args.event_id, args.status)
    except (ValueError, sqlite3.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
