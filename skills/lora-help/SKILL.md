---
name: lora-help
description: 解释 Lora Skills 的技能环境：安装、独立技能调用、playbooks 与原则；用于 /lora-help，不启动用户请求的工作。
disable-model-invocation: true
---

# Lora help

Reply to the user's question and link the local file that defines the detail. A request to do work is not a help question. Bug reports are auto-routed to `skill:debug`. Other work starts with `skill:lora-mode` or the skill identifier the user gave. The `oil-ui`, `oil-frontend`, `oil-ux`, and `oil-motion-effect` mirrors keep upstream implicit invocation. Every other skill except `debug` needs an explicit call.

## Find the answer

| Question | Read |
|---|---|
| Install or discover skills | [`../../README.md`](../../README.md), [`skill:setup-lora-skills`](../setup-lora-skills/SKILL.md) |
| Start or route a task | [`skill:lora-mode`](../lora-mode/SKILL.md) |
| Pick a workflow | [`routing-matrix.md`](../lora-mode/references/routing-matrix.md) |
| Pick a playbook | [`SKILL.md`](../lora-mode/SKILL.md) and `lora-mode/playbooks/` |
| Pick a principle | [`skill:engineering-principles`](../engineering-principles/SKILL.md) |
| Worker or host behavior | [`worker-contract.md`](../lora-mode/references/worker-contract.md), [`host-adapters.md`](../lora-mode/references/host-adapters.md) |
| Prove behavior | [`functional-verification`](../functional-verification/SKILL.md), `create-verification-skill`, `maintain-verification-skill` |
| Formal verification | `create-formal-verification-skill`, `maintain-formal-verification-skill`, `statechart` |
| Governance or provenance | [`../../docs/skill-governance.md`](../../docs/skill-governance.md), [`../../docs/engineering-workflow.md`](../../docs/engineering-workflow.md) |

## Skill map

- Understand and improve a request: `in-your-own-words` (含 plain-language `/bro` 模式), `sharpen`, `reframe`.
- Investigate and explain: `how`, `why`, `teach`, `recall`, `figure-it-out`, `show-me-your-work`.
- Explore a product idea, test feasibility, compare alternatives, or scope the first version: `brainstorm`.
- Design and assess: `architecture-design`, `arena`, `council`, `blast-radius`.
- Draft a PR or Issue: `pr-open` or `issue-draft`. Both use `why` for impact and `how` for behavior. Each works without invoking `lora-mode`.
- Use and verify: `technical-writing`, `unslop`, `create-verification-skill`, `maintain-verification-skill`, `create-formal-verification-skill`, `maintain-formal-verification-skill`, `statechart`.
- Clean and improve: `no-comments`, `no-prose`, `correct`; 复盘、教训捕获与工作方式捕获见 `lora-mode` 的 playbooks/references。
- Parallel work: `swarm`, under `lora-mode` worker rules.
- Setup: `setup-lora-skills`.
- Engineering principles and TypeScript rules: `engineering-principles`.

Read a skill's frontmatter before recommending it. Give one explicit call, such as `$sharpen` or `/no-comments`. Bug reports use `debug` automatically; `oil-ui`, `oil-frontend`, `oil-ux`, and `oil-motion-effect` keep upstream implicit invocation. Do not recommend `/poteto-mode`. Absent from this installation.

For Codex global installs, the shared copy is `~/.agents/skills/`. Codex may hide skills marked for explicit calls from its model-visible list. Use `$skill` when the host exposes it. Otherwise read the installed `SKILL.md` and label that as a fallback, not native discovery.

## Troubleshooting

- If a skill did not load, use its explicit `$skill` or `/skill` call. Do not claim automatic discovery worked without a trace.
- If a worker failed, check its ownership, current-head evidence, and `PASS` / `ISSUES` / `BLOCKED` result.
- A model is unavailable: use the current configuration and report the host restriction. Do not substitute an upstream default.
- A command is missing: check the host and installation scope. Do not initialize CodeGraph or install dependencies without authorization.

Lead with the answer. Give at most one example prompt. Limit the reply to the map unless the user asks for more.
