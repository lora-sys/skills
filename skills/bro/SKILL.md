---
name: bro
description: Restate the last message in plain human language, with no jargon.
disable-model-invocation: true
---
## Lora runtime overrides

- Follow `skill:lora-mode` for opening restatement, routing, permissions, and completion. It overrides conflicting upstream defaults.
- Keep the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through `skill:lora-mode` host adapters. Do not commit, push, publish, deploy, or delete without the authorization Lora requires.


Restate your last message. Stop using jargon and speak coherently. State it more simply and concisely, like one human talking to another.
