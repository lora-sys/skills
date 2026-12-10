---
name: lora-help
description: Answer questions about Lora Skills, installation, independent skill calls, playbooks, and principles. Use for /lora-help; do not start the requested work.
disable-model-invocation: true
---

# Lora help

Answer the user's question and link the local file that owns the detail. A request to do work is not a help question. Route it through `skill:lora-mode`.

## Find the answer

| Question | Read |
|---|---|
| Install or discover skills | [`../../README.md`](../../README.md), [`skill:setup-lora-skills`](../setup-lora-skills/SKILL.md) |
| Start or route a task | [`skill:lora-mode`](../lora-mode/SKILL.md) |
| Pick a workflow | [`routing-matrix.md`](../lora-mode/references/routing-matrix.md) |
| Pick a playbook | [`SKILL.md`](../lora-mode/SKILL.md) and `lora-mode/playbooks/` |
| Pick a principle | [`engineering-principles.md`](../lora-mode/references/engineering-principles.md) or a `principle-*` skill |
| Worker or host behavior | [`worker-contract.md`](../lora-mode/references/worker-contract.md), [`host-adapters.md`](../lora-mode/references/host-adapters.md) |
| Prove behavior | [`functional-verification`](../functional-verification/SKILL.md), `create-verification-skill`, `maintain-verification-skill` |
| Formal verification | `create-formal-verification-skill`, `maintain-formal-verification-skill`, `statechart` |
| Governance or provenance | [`../../docs/skill-governance.md`](../../docs/skill-governance.md), [`../../docs/engineering-workflow.md`](../../docs/engineering-workflow.md) |

## Skill map

- Understand and improve a request: `in-your-own-words`, `sharpen`, `reframe`, `bro`.
- Investigate and explain: `how`, `why`, `teach`, `recall`, `ketchup`, `ketchup-video`, `figure-it-out`, `show-me-your-work`.
- Design and assess: `architect`, `arena`, `interrogate`, `blast-radius`, `benchmark-checklist`.
- Implement and verify: `tdd`, `typescript-best-practices`, `technical-writing`, `unslop`, `create-verification-skill`, `maintain-verification-skill`, `create-formal-verification-skill`, `maintain-formal-verification-skill`, `statechart`.
- Clean and improve: `no-comments`, `no-prose`, `correct`, `reflect`, `automate-me`.
- Parallel work: `swarm`, under `lora-mode` worker rules.
- Product-specific workflows: `make-bot-ui`, `ketchup`, `ketchup-video`.
- Setup: `setup-lora-skills`.
- One-rule guidance: every `principle-*` directory.

Read a skill's frontmatter before recommending it. Give one example explicit call, such as `$sharpen` or `/no-comments`; use `lora-mode` as the automatic task entry rather than an explicit-only example. Do not recommend `/poteto-mode`; it is not installed.

For Codex global installs, the shared copy is `~/.agents/skills/`. Codex may hide explicit-only skills from its model-visible list. Use `$skill` only when the host actually exposes it; otherwise read the installed `SKILL.md` and label that as a fallback, not native discovery.

## Troubleshooting

- A skill did not load: use its explicit `$skill` or `/skill` call. Do not claim automatic discovery worked without a trace.
- A worker failed: check its ownership, current-head evidence, and `PASS` / `ISSUES` / `BLOCKED` result.
- A model is unavailable: keep the current configuration and report the host restriction. Do not substitute an upstream default.
- A command is missing: check the host and installation scope. Do not initialize CodeGraph or install dependencies without authorization.

Lead with the answer. Give at most one example prompt. Keep it short unless the user asks for the full map.
