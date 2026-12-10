---
name: principle-attack-the-premise
description: "Apply when two or more fixes that share one premise have failed the same gate. Write the premise down and test it directly before you write another fix that assumes it."
disable-model-invocation: true
---
## Lora runtime overrides

- Follow `skill:lora-mode` for opening restatement, routing, permissions, and completion. It overrides conflicting upstream defaults.
- Keep the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through `skill:lora-mode` host adapters. Do not commit, push, publish, deploy, or delete without the authorization Lora requires.


# Attack the Premise

When two or more fixes that share one premise have failed the same gate, suspect the premise, not the fixes.

- Write the premise down: the one sentence every failed fix assumed.
- Test it before the next fix. Find an observation that would come out differently if the premise were false, and make it. Look at how the failures are distributed, not only at how large they are.
- If the evidence contradicts the premise, look for what the failures share that it did not predict. If one part always lands on the losing side, change what puts it there instead of adding a mechanism that cleans up after it.

Do not start the next fix before the premise is written down and tested.
