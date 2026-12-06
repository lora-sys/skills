from __future__ import annotations

import importlib.util
import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
SPEC = importlib.util.spec_from_file_location("session_audit", TOOLS / "session_audit.py")
audit_module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = audit_module
SPEC.loader.exec_module(audit_module)


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(record) for record in records) + "\n", encoding="utf-8")


class SessionAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_claude_excludes_injection_and_sidechain(self) -> None:
        path = self.root / "s1.jsonl"
        write_jsonl(
            path,
            [
                {
                    "type": "attachment",
                    "attachment": {"type": "skill_listing", "names": ["debug", "lora-mode"]},
                    "timestamp": "2026-11-20T09:59:00Z",
                },
                {
                    "type": "user",
                    "message": {"role": "user", "content": "<system-reminder>ctx</system-reminder>"},
                    "timestamp": "2026-11-20T10:00:00Z",
                },
                {
                    "type": "user",
                    "message": {"role": "user", "content": "修复登录页的报错，给验证证据"},
                    "timestamp": "2026-11-20T10:01:00Z",
                },
                {
                    "type": "assistant",
                    "message": {
                        "role": "assistant",
                        "content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "debug"}}],
                    },
                    "timestamp": "2026-11-20T10:02:00Z",
                },
                {
                    "type": "assistant",
                    "message": {
                        "role": "assistant",
                        "content": [
                            {
                                "type": "tool_use",
                                "name": "Read",
                                "input": {"file_path": "/repo/skills/lora-mode/playbooks/bug-fix.md"},
                            }
                        ],
                    },
                    "timestamp": "2026-11-20T10:03:00Z",
                },
                {
                    "type": "user",
                    "message": {"role": "user", "content": "继续"},
                    "timestamp": "2026-11-20T10:04:00Z",
                },
                {
                    "type": "user",
                    "isSidechain": True,
                    "message": {"role": "user", "content": "重新设计整个前端"},
                    "timestamp": "2026-11-20T10:05:00Z",
                },
            ],
        )
        session = audit_module.parse_claude(path)
        self.assertEqual(session.session_id, "s1")
        self.assertIs(session.metadata_exposed, True)
        self.assertEqual([turn.kind for turn in session.turns], ["task", "continuation"])
        task = session.turns[0]
        self.assertTrue(task.expected_debug)
        self.assertTrue(task.expected_lora)
        self.assertIn("debug", task.skill_calls)
        self.assertIn("lora-mode", task.file_opens)
        self.assertEqual(sum(1 for item in session.items if item.kind == "injected"), 1)

    def test_claude_skill_listing_without_lora_marks_not_exposed(self) -> None:
        path = self.root / "s2.jsonl"
        write_jsonl(
            path,
            [
                {
                    "type": "attachment",
                    "attachment": {"type": "skill_listing", "names": ["example"]},
                }
            ],
        )
        self.assertIs(audit_module.parse_claude(path).metadata_exposed, False)

    def test_codex_ignores_event_msg_and_injections(self) -> None:
        path = self.root / "c1.jsonl"
        write_jsonl(
            path,
            [
                {"type": "session_meta", "payload": {"session_id": "c1"}, "timestamp": "2026-11-20T10:00:00Z"},
                {
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "developer",
                        "content": [{"type": "input_text", "text": "<skills_instructions>lora-mode</skills_instructions>"}],
                    },
                    "timestamp": "2026-11-20T10:00:01Z",
                },
                {
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "user",
                        "content": [{"type": "input_text", "text": "# AGENTS.md instructions\nrules"}],
                    },
                    "timestamp": "2026-11-20T10:00:02Z",
                },
                {
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "user",
                        "content": [{"type": "input_text", "text": "查一下为什么构建失败"}],
                    },
                    "timestamp": "2026-11-20T10:01:00Z",
                },
                {
                    "type": "response_item",
                    "payload": {
                        "type": "custom_tool_call",
                        "name": "exec",
                        "input": "await tools.exec_command({cmd: 'cat skills/lora-mode/SKILL.md'})",
                    },
                    "timestamp": "2026-11-20T10:02:00Z",
                },
                {
                    "type": "event_msg",
                    "payload": {"type": "item_completed", "item": {"type": "message", "role": "user", "content": "查一下"}},
                    "timestamp": "2026-11-20T10:03:00Z",
                },
                {
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "user",
                        "content": [
                            {
                                "type": "input_text",
                                "text": "[T3 Code: scheduled task sent this prompt, not the user typing] 清理文档",
                            }
                        ],
                    },
                    "timestamp": "2026-11-20T10:04:00Z",
                },
            ],
        )
        session = audit_module.parse_codex(path)
        self.assertEqual([turn.kind for turn in session.turns], ["task", "automated"])
        self.assertTrue(session.metadata_exposed)
        task = session.turns[0]
        self.assertTrue(task.expected_lora)
        self.assertTrue(task.expected_debug)
        self.assertIn("lora-mode", task.file_opens)

    def test_pi_reads_tool_calls(self) -> None:
        path = self.root / "p1.jsonl"
        write_jsonl(
            path,
            [
                {"type": "session", "id": "p1", "timestamp": "2026-11-20T10:00:00Z"},
                {
                    "type": "message",
                    "message": {"role": "system", "content": "skills: lora-mode, debug"},
                    "timestamp": "2026-11-20T10:00:01Z",
                },
                {
                    "type": "message",
                    "message": {"role": "user", "content": [{"type": "text", "text": "新建一个页面"}]},
                    "timestamp": "2026-11-20T10:01:00Z",
                },
                {
                    "type": "message",
                    "message": {
                        "role": "assistant",
                        "content": [
                            {
                                "type": "toolCall",
                                "name": "bash",
                                "arguments": {"command": "sed -n 1,40p skills/lora-mode/SKILL.md"},
                            }
                        ],
                    },
                    "timestamp": "2026-11-20T10:02:00Z",
                },
            ],
        )
        session = audit_module.parse_pi(path)
        self.assertEqual(session.session_id, "p1")
        self.assertTrue(session.metadata_exposed)
        task = session.turns[0]
        self.assertTrue(task.expected_lora)
        self.assertIn("lora-mode", task.file_opens)

    def test_opencode_reads_messages_and_parts(self) -> None:
        path = self.root / "opencode.db"
        with sqlite3.connect(path) as connection:
            connection.executescript(
                """
                create table session_v2 (id text primary key, time_created integer, time_updated integer);
                create table message (id text primary key, session_id text, time_created integer, data text);
                create table part (id text primary key, message_id text, session_id text, time_created integer, data text);
                """
            )
            connection.execute("insert into session_v2 values ('s1', 1763000000000, 1763000100000)")
            connection.execute(
                "insert into message values ('m1', 's1', 1763000000001, ?)",
                (json.dumps({"role": "user"}),),
            )
            connection.execute(
                "insert into part values ('p1', 'm1', 's1', 1763000000002, ?)",
                (json.dumps({"type": "text", "text": "修复 CLI 的 bug"}),),
            )
            connection.execute(
                "insert into message values ('m2', 's1', 1763000000003, ?)",
                (json.dumps({"role": "assistant"}),),
            )
            connection.execute(
                "insert into part values ('p2', 'm2', 's1', 1763000000004, ?)",
                (
                    json.dumps(
                        {
                            "type": "tool",
                            "tool": "bash",
                            "state": {"input": {"command": "cat skills/debug/SKILL.md"}},
                        }
                    ),
                ),
            )
        sessions = audit_module.parse_opencode(path)
        self.assertEqual(len(sessions), 1)
        task = sessions[0].turns[0]
        self.assertTrue(task.expected_debug)
        self.assertIn("debug", task.file_opens)

    def test_orca_index_resolves_native_ids(self) -> None:
        path = self.root / "orca.db"
        with sqlite3.connect(path) as connection:
            connection.execute("create table agent_session_records (session_id text primary key, record_json text)")
            connection.execute(
                "insert into agent_session_records values ('r1', ?)",
                (
                    json.dumps(
                        {
                            "provider": "claude",
                            "createdAt": 1763000000000,
                            "providerHandleChain": [{"handle": {"sessionId": "s1"}}],
                        }
                    ),
                ),
            )
            connection.execute(
                "insert into agent_session_records values ('r2', ?)",
                (
                    json.dumps(
                        {
                            "provider": "claude",
                            "createdAt": 1763000001000,
                            "providerHandleChain": [],
                        }
                    ),
                ),
            )
        index = audit_module.orca_index(path)
        self.assertEqual(index["records"], 2)
        self.assertEqual(index["with_handle"], 1)
        self.assertEqual(index["providers"]["claude"], 2)
        self.assertEqual(index["session_ids"], ["s1"])

    def test_report_does_not_include_prompt_text(self) -> None:
        path = self.root / "s1.jsonl"
        prompt = "修复登录页的报错，给验证证据"
        write_jsonl(
            path,
            [
                {
                    "type": "user",
                    "message": {"role": "user", "content": prompt},
                    "timestamp": "2026-11-20T10:01:00Z",
                }
            ],
        )
        source = {
            "name": "claude",
            "adapter": "claude_jsonl",
            "root": str(self.root),
            "root_label": "fixture",
        }
        stats, context = audit_module.audit(
            [source], date(2026, 11, 1), date(2026, 11, 30), 1024 * 1024, None
        )
        payload = {
            "stores": [audit_module.store_payload(store) for store in stats],
            "coverage": context["coverage"],
            "regression_cases": audit_module.build_regression_cases(
                stats, context["sessions_by_store"]
            ),
        }
        serialized = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn(prompt, serialized)
        self.assertNotIn("登录页", serialized)
        self.assertEqual(payload["stores"][0]["task_turns"], 1)


if __name__ == "__main__":
    unittest.main()
