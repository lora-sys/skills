---
name: how
description: 解释代码如何工作、子系统架构、运行时流程、改动前通读以及放置、归属与分层问题；了解动机或设计理由用 why。
disable-model-invocation: true
---
## Lora runtime overrides

- Follow the current user request and this skill. When the user explicitly invokes `skill:lora-mode`, its opening restatement, routing, permissions, and completion contract also applies and overrides conflicting upstream defaults.
- Keep the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through the host adapter table in `../lora-mode/references/host-adapters.md`. Do not commit, push, publish, deploy, or delete without the authorization the user requires.


# How

## Writing mode for PRs and Issues

Trace one concrete example from the trigger to the visible result. For a PR, use the diff and checks to explain what changed. For an Issue, describe the reported steps. Compare the actual and expected results. Separate reports from verified behavior. If evidence is missing, state the gap. Return this explanation to the draft. Do not delegate or run the standalone workflow below.

## Standalone investigation

Explore the codebase to answer "how does X work?" questions.

If the scope is ambiguous, state your interpretation and explore. The user can redirect.

## 1. Explain

If you have permission to delegate, ask one general-purpose subagent to investigate and explain without making changes: `Task` with `subagent_type: generalPurpose` and `readonly: true` in Cursor, `Agent` in Claude Code (`subagent_type: general-purpose`), `task` in OpenCode (`subagent_type: general`), `spawn_agent` in Codex. If you cannot delegate, investigate and write the answer yourself. When you delegate, include the user's question and this brief:

> You are writing an architectural explanation for a senior engineer. Explore the codebase and write an explanation that a senior engineer unfamiliar with this area could read and walk away with a solid mental model. They should understand the architecture well enough to start working in it confidently. Do not change files.

## 2. Present

If you delegated the investigation, preserve the explanation. Edit it for clarity or to add context from the conversation.
