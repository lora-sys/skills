---
name: setup-lora-skills
description: 检查或安装 Lora Skills 的技能与宿主入口；不改变模型选择或推理预算。
disable-model-invocation: true
---

# Set up Lora Skills

Preserve the host's model, cost, reasoning, scheduling, and review settings.

1. Identify the host and requested scope. If the install location is unclear, consult [host adapters](../lora-mode/references/host-adapters.md).
2. For a check, skip installation and go straight to verification. To list available skills in the source repository, use `npx skills add . --list`.
3. For an install, select the requested skills and host. Recommend the full set for `lora-mode`. It needs `in-your-own-words` at startup and other skills as the task changes. Reserve `--skill '*'` for requests to install all skills. Leave unrelated files intact.
4. Verify that you can read each requested `SKILL.md` in the target installation. Check the host's skill list too. A host can hide an installed skill. Report source differences and explain how to fix missing or unreadable files. When troubleshooting, distinguish file access from native invocation.
5. Do not apply the [optional host instructions](assets/lora-preload.md) without approval for the target `AGENTS.md`. If approved, verify that the host loaded them.
