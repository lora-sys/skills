# Lora host preload

Add this block to the host's global or project `AGENTS.md` when the user asks for deterministic Lora routing. Do not add it silently during a normal skill install.

- Before any work tool for a coding or documentation task, including a one-line fix, load `lora-mode`. In OpenCode call the `skill` tool with id `lora-mode`; in Claude Code use `Skill`. If the host hides it, read `~/.agents/skills/lora-mode/SKILL.md` and label the fallback.
- The first output after loading must be one sentence with the goal, acceptance condition, and boundary. Load `in-your-own-words` or read `~/.agents/skills/in-your-own-words/SKILL.md` before writing it. Do this before shell, search, read, edit, or delegation tools.
- After loading `lora-mode`, the first work action is to output `ROUTE: <primary> [+ <required companion>]` and read both. Use `ROUTE: inline` only for one localized change with no interface, shared module, or behavior-contract impact; never for refactors, public contracts, or Web surfaces.
- Before a code review or reading a review diff, load `no-comments` or read `~/.agents/skills/no-comments/SKILL.md`. Complete that pass before functional review.
- Before delivering prose, a report, a PR body, or a review, load `unslop` or read `~/.agents/skills/unslop/SKILL.md`. Do not load `sharpen` unless the user explicitly asks to deepen or rewrite the task.
- For every worker kickoff, line 1 is `Read /absolute/path/to/skills/lora-mode/references/worker-contract.md before anything else.` Line 2 is `Read /absolute/path/to/skills/show-me-your-work/SKILL.md before starting work.` Use real absolute paths.
- A cancelled question, tool error, or silence never authorizes deletion, commit, push, deployment, or external writes.
- A command spawn failure is not proof that a tool is absent. For pytest, if `rtk pytest` cannot find a binary, try `rtk python3 -m pytest -q` before reporting the environment missing.
