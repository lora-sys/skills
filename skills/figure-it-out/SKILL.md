---
name: figure-it-out
description: "Design an auditable playbook when no narrower one fits: a large migration, an ambitious multi-part change, or work a human reviews after stepping away. Scales rigor to the task, runs a hypothesis loop, and logs decisions. Use for /figure-it-out or 'figure it out'."
disable-model-invocation: true
---
## Lora runtime overrides

- Follow `skill:lora-mode` for opening restatement, routing, permissions, and completion. It overrides conflicting upstream defaults.
- Use the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through `skill:lora-mode` host adapters. Do not commit, push, publish, deploy, or delete without the authorization Lora requires.

# Figure it out

When the task matches no playbook, design one. Before any code, design the workflow: a sequence of phases that scales rigor to the task, runs the scientific method, and leaves a decision trail a human can audit after stepping away.

## Start

Open a todolist whose first item is to read `skill:engineering-principles`. Then add the phases below as todos.

## Phase A: Frame

Ground first, then commit. Don't start the run until you can state:

- The definition of done as a falsifiable predicate (the **prove-it-works** principle in `skill:engineering-principles`).
- Scope, quantified: rough units and effort, plus the blockers grounding surfaced.
- The rigor level, biased high. One-way doors and changes with wide impact get more. Reversible low-stakes steps get less. Rigor is gates and artifacts, not "try harder."

Present the framing and tradeoffs before committing to a long run. Reversible work proceeds (the **never-block-on-the-human** principle in `skill:engineering-principles`), but a multi-hour run requires one checkpoint.

## Phase B: Design the workflow

Decompose into atomic, independently landable units. Sequence riskiest-unknown-first. Scaffold and verification come before features (the **data-before-logic** principle in `skill:engineering-principles`).

- Build the verification harness before the work, with the baseline captured from the pre-change state. The check then reads as "old value vs new value."
- For one-way-door design decisions, run `skill:architecture-design` (it may run **arena**). Skip it for mechanical work whose shape is already concrete. A second arena over a settled design is over-engineering (the **laziness-protocol** principle in `skill:engineering-principles`).
- Decide what runs in parallel. Parallelize only across seams, and give each worker its own worktree or branch (the **separate-before-serializing-shared-state** principle in `skill:engineering-principles`). Split into only as many parallel workers as needed. Pick each subagent's reasoning level for the job, per the Subagents section of the **lora-mode** skill.
- Write the designed phase list down. That list is what the human reviews.

Then execute the design. Add its steps to the todolist as concrete items between the Phase C and Phase D entries. Run each under the Phase C loop discipline, and weave the Phase D log through them, a row as each step finishes. Do not save the whole trail for the end.

## Phase C: Run the loop

Each unit is an experiment. State the hypothesis, make the smallest change, measure against the predicate on the real artifact, keep it if it advanced, revert it if it didn't. Apply the **sequence-verifiable-units** principle in `skill:engineering-principles`, verifying each unit before starting the next instead of batching checks at the end.

- Verify by inspecting the artifact, never a self-report. When something passes too easily, suspect the observation method before the system.
- Pair delegated work with a judge. If a worker games the gate, reset and harden the contract. If the gate itself is wrong, fix the gate in its own change instead of working around it.
- A verdict is VERIFIED, NOT VERIFIED, or INCONCLUSIVE. Inconclusive is not a pass. Don't hide a negative.

## Phase D: Keep the audit trail

Log the run via the **show-me-your-work** skill. figure-it-out's work is usually ambitious enough to commit the trail so the reviewer can read it in the PR. The trail plus the diff is what lets the human come back and trust the work.

## Phase E: Verify and hand back

Check the whole against the Phase A predicate on the real product, not just the harness. Encode any recurring correction as a gate, a lint rule, a check, or a script (the **encode-lessons-in-structure** principle in `skill:engineering-principles`).

**Reply:** the playbook you designed, the rigor level and why, the decision-trail path, what's verified against the predicate, and what's still open.
