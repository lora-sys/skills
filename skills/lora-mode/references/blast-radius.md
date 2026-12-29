# Impact on callers and dependencies

Use this when the user asks what a change could break outside the diff, or asks for evidence that a suspicious change is safe. Do not run it for every code change or PR.

1. Read the diff and identify the behavior that changed, including implicit behavior not obvious from the changed lines.
2. Trace affected callers and boundaries. Follow runtime order, serialized data, external library behavior, flags, and downstream consumers when the diff gives a reason to inspect them.
3. State the one or two facts the safety conclusion depends on. A list of callers or hypothetical risks is not a conclusion.
4. Use the least expensive check that can verify those facts. Inspect the source and pinned dependencies to rule out a specific failure. If needed, run the app or exercise the real code with a short script or existing test. Do not add tests unless the user asks.
5. Distinguish confirmed risks from those you ruled out. Cite file and line evidence, say where each claim stopped, and state what remains unknown. Do not call the whole change safe because one assumption passed.

This adapts [pstack blast-radius](https://github.com/backnotprop/pstack/blob/main/skills/blast-radius/SKILL.md) to lora-mode's scope and verification rules. For PR impact statements, see `references/change-impact.md`.
