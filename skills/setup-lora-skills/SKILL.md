---
name: setup-lora-skills
description: Check or install Lora Skills and their host entry points. Does not change model selection or reasoning budgets.
disable-model-invocation: true
---

# Set up Lora Skills

Lora keeps model selection, low-cost preference, reasoning levels, review budgets, and subagent models in the existing host configuration. This skill never writes model defaults or replaces that configuration.

1. Read the repository `README.md` and `docs/skill-governance.md`.
2. Detect the current host and its project and global skill directories. Use `../lora-mode/references/host-adapters.md`.
3. List available repository skills with `npx skills add . --list`.
4. Install only the skills the user named, or all with `--skill '*'`. Use the detected host agent and the requested project or global scope.
5. Verify the Claude Code symlink resolves, the Codex and OpenCode entries resolve, and the host skill list shows each installed skill.
6. Offer the host preload in [`assets/lora-preload.md`](assets/lora-preload.md). It makes small edits, review order, prose cleanup, and worker handoffs deterministic. Apply it only to the global or project `AGENTS.md` scope the user authorizes, then verify the host loaded it.
7. Run the repository governance checks. Report missing entry points and drift; do not silently overwrite unrelated local skills.

Changing models is outside this skill. Use the host's existing configuration and preserve Lora's current scheduling system.
