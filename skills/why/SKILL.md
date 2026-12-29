---
name: why
description: 解释某个设计为何如此、为何选择某方案、设计理由、回归、事后复盘或数据阈值依据，并返回有引用的决策与取舍说明；了解运行时行为用 how。
disable-model-invocation: true
---
## Lora runtime overrides

- Follow the current user request and this skill. When the user explicitly invokes `skill:lora-mode`, its opening restatement, routing, permissions, and completion contract also applies and overrides conflicting upstream defaults.
- Keep the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through the host adapter table in `../lora-mode/references/host-adapters.md`. Do not commit, push, publish, deploy, or delete without the authorization the user requires.


# Why

## Writing mode for PRs and Issues

Use the request, report, decision record, or observed impact to explain why the change matters. Explain who faces the problem and what happens to them. Cite the source when available. If the motive or root cause is unknown, say so. Do not infer intent from the diff. Return the rationale to the draft without starting a separate history investigation.

## Standalone investigation

Answer from the record, not the code: read the commits and PR discussions that introduced the target and each later change, and other sources if the trail is thin. Cite what the authors wrote, mark your own inferences as inferences, and say what the record does not answer.
