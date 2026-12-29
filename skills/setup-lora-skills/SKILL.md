---
name: setup-lora-skills
description: 检查或安装 Lora Skills 的技能与宿主入口；不改变模型选择或推理预算。
disable-model-invocation: true
---

# Set up Lora Skills

Preserve the host's model, cost, reasoning, scheduling, and review settings.

1. Identify the host and requested scope. If the install location is unclear, consult [host adapters](../lora-mode/references/host-adapters.md).
2. For a check, inspect the requested entries in the host's skill list and stop. To list available skills in the source repository, use `npx skills add . --list`.
3. For an install, select the requested skills and host. Reserve `--skill '*'` for requests to install all skills. Leave unrelated files intact.
4. Verify each installed entry resolves to its `SKILL.md` and appears in the target host's list. Report missing entries and differences from the source.
5. Do not apply the [optional host instructions](assets/lora-preload.md) without approval for the target `AGENTS.md`. If approved, verify that the host loaded them.
