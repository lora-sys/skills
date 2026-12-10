---
name: principle-type-system-discipline
description: "Apply when designing types, reviewing a function signature, or writing code in any statically-typed language. Make illegal states unrepresentable, brand semantic primitives, parse external data at boundaries, exhaust variants, derive from authoritative schemas."
disable-model-invocation: true
---
## Lora runtime overrides

- Follow `skill:lora-mode` for opening restatement, routing, permissions, and completion. It overrides conflicting upstream defaults.
- Keep the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through `skill:lora-mode` host adapters. Do not commit, push, publish, deploy, or delete without the authorization Lora requires.


# Type System Discipline

Make the compiler reject impossible states, mismatched primitives, and unhandled variants.

- **Brand semantic primitives.** If two arguments share a primitive type but mean different things, give each its own type. Validate once at creation.
- **External data is untyped until parsed.** JSON, RPC payloads, CLI args, config, environment variables, and database rows go through a parse function at the boundary that returns the typed model.
- **Derive types from authoritative schemas.** When a schema file owns a shape, derive the type from it instead of hand-rolling a parallel one.

For TypeScript syntax, see the **typescript-best-practices** skill.
