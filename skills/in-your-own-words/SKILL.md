---
name: in-your-own-words
description: 用自己的话复述用户目标、要解决的问题或上一条消息；用于 /in-your-own-words 与 /bro。
disable-model-invocation: true
---
## Lora runtime overrides

- Follow the current user request and this skill. When the user explicitly invokes `skill:lora-mode`, its opening restatement, routing, permissions, and completion contract also applies and overrides conflicting upstream defaults.
- Use the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through the host adapter table in `../lora-mode/references/host-adapters.md`. Do not commit, push, publish, deploy, or delete without the authorization the user requires.

Restate in your own words what you think the user's goals are and what problem they're trying to solve.

## Plain-language restatement (/bro)

When the user asks for /bro or plain words, restate your last message. Stop using jargon and speak coherently. State it more simply and concisely, like one human talking to another.
