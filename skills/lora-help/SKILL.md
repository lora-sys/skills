---
name: lora-help
description: 解释 Lora Skills 的技能环境：安装、独立技能调用、playbooks 与原则；用于 /lora-help，不启动用户请求的工作。
disable-model-invocation: true
---

# Lora help

Answer the question without starting the work. If the user names a skill, start with its `SKILL.md`. Otherwise use the matching entry below. Stop when you have the answer. Do not load `lora-mode` unless the user invokes it.

## Find the answer

| Question | Read |
|---|---|
| Install a skill | [Setup](../setup-lora-skills/SKILL.md) |
| Phrase a request | State the goal, constraints, and one observable result. Example: “Fix the setup link and check that it opens. Leave other wording intact.” |
| Pick a workflow or playbook in `lora-mode` | [Routing matrix](../lora-mode/references/routing-matrix.md) |
| Pick a principle | [`skill:engineering-principles`](../engineering-principles/SKILL.md) |
| Worker responsibilities | [Worker contract](../lora-mode/references/worker-contract.md) |
| Host behavior | [Host adapters](../lora-mode/references/host-adapters.md) |
| Prove behavior | [`functional-verification`](../functional-verification/SKILL.md), `create-verification-skill`, `maintain-verification-skill` |
| Formal verification | `create-formal-verification-skill`, `maintain-formal-verification-skill`, `statechart` |

If the user asks about [maintenance policy](../../docs/skill-governance.md) or [upstream sources](../../NOTICE), consult the corresponding file in the source repository. Skip both for routine edits and usage questions.

## Skill map

- Understand and improve a request: `in-your-own-words` (含 plain-language `/bro` 模式), `sharpen`, `reframe`.
- Investigate and explain: `how`, `why`, `teach`, `recall`, `figure-it-out`, `show-me-your-work`.
- Explore a product idea, test feasibility, compare alternatives, or scope the first version: `brainstorm`.
- Design and assess: `architecture-design`, `arena`, `council`, `blast-radius`.
- Draft a PR or Issue: `pr-open` or `issue-draft`. Both use `why` for impact and `how` for behavior. Each works without invoking `lora-mode`.
- Write or edit: `technical-writing`, `unslop`.
- Clean and improve: `no-comments`, `no-prose`, `correct`; 复盘、教训捕获与工作方式捕获见 `lora-mode` 的 playbooks/references。
- Parallel work: `swarm`, under `lora-mode` worker rules.

For other tasks, use the [routing matrix](../lora-mode/references/routing-matrix.md) to suggest a skill and show the user how to call it.

Check the [host policy](../lora-mode/references/host-adapters.md) before recommending automatic use. Users can request any installed skill by name.

Codex stores shared global skills in `~/.agents/skills/`. Use `$skill` when available. If Codex hides the entry, read the installed `SKILL.md` and continue. If the read fails, identify the skill and explain which step the failure blocks. Tell the user how to fix it. Explain the loading method when the user asks or needs help troubleshooting. A file read does not prove native discovery.

## Troubleshooting

- If a skill did not load, use its explicit `$skill` or `/skill` call. Do not claim automatic discovery worked without a trace.
- If a worker failed, check its ownership, current-head evidence, and `PASS` / `ISSUES` / `BLOCKED` result.
- A model is unavailable: use the current configuration and report the host restriction. Do not substitute an upstream default.
- A command is missing: check the host and installation scope. Do not install dependencies without authorization.

Lead with the answer. Give at most one example prompt. Limit the reply to the map unless the user asks for more.
