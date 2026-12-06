# Agent session audit

Generated: `2026-12-06T06:46:27.220910Z`  
Window: `2026-02-15` to `2026-12-06`  
Parser: `1`  
Mode: read-only. No session store was modified.

## Coverage

| Store | Adapter | Sessions | Records (dup) | Task turns | Malformed | Range | Metadata |
|---|---|---:|---:|---:|---:|---|---|
| claude | claude_jsonl | 603 | 320570 (0) | 1226 | 0 | 2026-11-07T08:36:03.575000Z – 2026-12-06T06:46:19.437000Z | yes |
| codex | codex_jsonl | 146 | 21845 (26) | 56 | 0 | 2026-11-24T01:56:00.616000Z – 2026-12-06T06:06:53.079000Z | yes |
| pi | pi_jsonl | 277 | 29629 (0) | 604 | 0 | 2026-10-25T12:26:57.326000Z – 2026-11-20T11:12:41.623000Z | yes |
| opencode | opencode_sqlite | 181 | 6360 (0) | 500 | 0 | 2026-02-15T06:45:10.067000Z – 2026-10-25T10:56:55Z | unknown |

## Trigger observations

| Store | lora expected | skill call | file open | any | debug expected | skill call | file open | any |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| claude | 884 | 38 | 152 | 190 | 407 | 7 | 10 | 17 |
| codex | 27 | 0 | 4 | 4 | 6 | 0 | 1 | 1 |
| pi | 466 | 0 | 177 | 177 | 222 | 0 | 14 | 14 |
| opencode | 274 | 0 | 0 | 0 | 70 | 0 | 0 | 0 |

## Playbooks opened in expected lora-mode turns

| Playbook | Turns |
|---|---:|
| `pr-open` | 88 |
| `pr-babysit` | 81 |
| `autonomous-run` | 67 |
| `web-feature` | 58 |
| `post-merge-cleanup` | 57 |
| `backend-feature` | 55 |
| `bug-fix` | 47 |
| `takeover` | 45 |
| `reflect` | 41 |
| `pr-review` | 25 |
| `eval` | 24 |
| `file-pr` | 19 |
| `investigation` | 19 |
| `code-cleanup` | 14 |
| `publish` | 10 |

## Coverage gaps

- Orca index: 9 records, 2 without a session handle, 8 resolve to a native session, 0 unresolved. Index rows are not counted as sessions.
- `zcode` at `~/.zcode/v2/tasks-index.sqlite`: tasks index stores titles and status, not message transcripts (20 records counted, 0 parsed).
- `antigravity` at `~/.gemini/antigravity-cli/conversations`: conversation steps are binary protobuf payloads without a stable public schema (50 records counted, 0 parsed).

## Regression cases

Session identifiers are hashes. Prompts are not included.

| Store | Session | Date | Expected | Skill call | File open | Work tools | Negative control |
|---|---|---|---|---|---:|---:|---|
| claude | 729bdafc01ce | 2026-11-28 | lora-mode | no | no | 8 | ac8bb492ba76 (lora-mode) |
| codex | 25240b52ab81 | 2026-11-24 | lora-mode | no | no | 261 | 9af95c9f18cb (lora-mode) |
| pi | 94ba19caf0ff | 2026-10-29 | lora-mode, debug | no | no | 33 | cb4188580731 (lora-mode) |
| opencode | fdc2338076ce | 2026-02-15 | lora-mode | no | no | 3 | none |

## Definitions and limits

- Keyword candidates over-count routine tasks and under-count terse tasks; they are not a gold set.
- Metadata exposure is yes when at least one tracked skill name appears in the harness skill listing; it is unknown where the transcript does not carry that listing.
- Workflow execution is represented only by playbook paths; tool order and outcome are not graded.
- Claude sidechains and compact summaries are excluded. Codex event_msg rows are ignored to avoid double counting response_item rows.
- Orca rows are an index, not a second session count. Unsupported stores are reported with zero parsed sessions.
- Counts are a snapshot at generation time; a running session can add records between scans.
- The audit reads local files only. It does not upload raw prompts or session contents.
