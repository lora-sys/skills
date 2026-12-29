# Lora host preload

Skip this block during normal installation. Apply it to the host's global or project `AGENTS.md` at the user's request.

- If the user names `lora-mode`, load it and follow its restatement and routing instructions. Otherwise start the authorized task without loading it.
- Before a code review or reading a review diff, load `no-comments` or read `~/.agents/skills/no-comments/SKILL.md`. Complete that pass before functional review.
- Before delivering prose, a report, a PR body, or a review, load `unslop` or read `~/.agents/skills/unslop/SKILL.md`. Do not load `sharpen` unless the user explicitly asks to deepen or rewrite the task.
- For every worker kickoff, line 1 is `Read /absolute/path/to/skills/lora-mode/references/worker-contract.md before anything else.` Line 2 is `Read /absolute/path/to/skills/show-me-your-work/SKILL.md before starting work.` Use real absolute paths.
- A cancelled question, tool error, or silence never authorizes deletion, commit, push, deployment, or external writes.
- A command spawn failure is not proof that a tool is absent. For pytest, if `rtk pytest` cannot find a binary, try `rtk python3 -m pytest -q` before reporting the environment missing.
