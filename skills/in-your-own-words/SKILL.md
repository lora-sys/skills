---
name: in-your-own-words
description: "Restate in your own words what you think the user's goals are and what problem they're trying to solve, or restate the last message in plain human language. Use for /in-your-own-words and /bro."
disable-model-invocation: true
---
## Lora runtime overrides

- Follow `skill:lora-mode` for opening restatement, routing, permissions, and completion. It overrides conflicting upstream defaults.
- Use the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through `skill:lora-mode` host adapters. Do not commit, push, publish, deploy, or delete without the authorization Lora requires.

Restate in your own words what you think the user's goals are and what problem they're trying to solve.

## Plain-language restatement (/bro)

When the user asks for /bro or plain words, restate your last message. Stop using jargon and speak coherently. State it more simply and concisely, like one human talking to another.
