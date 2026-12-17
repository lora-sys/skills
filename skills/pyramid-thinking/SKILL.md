---
name: pyramid-thinking
description: "Structure complex analysis and conclusion-first communication with the Pyramid Principle. Use for reports, articles, decision memos, proposals, investigations, diagnoses, recommendations, presentations, or answers that need a governing conclusion, MECE branches, logical grouping, and evidence. In Lora, use it as the default thinking layer for non-trivial reasoning at input, analysis, validation, expression, and presentation. Triggers include 'pyramid principle', 'MECE', 'SCQA', 'conclusion first', 'structure this analysis', 'why is this happening', and 'what should we do'. Not for simple factual replies, routine status updates, mechanical edits, or code-only edits with no explanatory deliverable."
---

# Pyramid thinking

Turn scattered facts into one defensible conclusion, then lead the reader to it.

The method has three directions:

- Think bottom-up. Group facts, draw insights, and keep grouping until a conclusion emerges.
- Analyze top-down. Break the conclusion or decision into independent questions that evidence can answer.
- Express top-down. State the conclusion first. Support it with grouped arguments and evidence.

These directions are iterative. If evidence defeats the conclusion, revise it. Do not defend it because it appeared first.

## Lora runtime overrides

- Follow `skill:lora-mode` for routing, permissions, evidence, and completion. It overrides conflicting defaults. Before any other tool call, read [the integration playbook](../lora-mode/playbooks/pyramid-thinking.md) at `../lora-mode/playbooks/pyramid-thinking.md` relative to this skill directory; it schedules this skill across the task.
- Use the active host model, cost, reasoning, review budget, and delegation limits. Do not switch models for this method.
- Use repository evidence and the user's facts. Do not invent numbers, sources, certainty, or approvals to complete a pyramid.
- This skill changes reasoning and expression, not authorization. Do not commit, push, publish, deploy, or write outside the assigned scope.
- A concise answer that passes the gate is enough. Do not expose the full worksheet unless the reader needs it.
- Use `skill:show-me-your-work` when the active workflow requires a decision trail. Keep that trail outside the deliverable unless requested.

## Select the smallest useful mode

| Mode | Purpose | Use when |
|---|---|---|
| `frame` | Define the problem and reader's question | Starting non-trivial work, clarifying a request, or changing scope |
| `analyze` | Organize evidence, test causes, form a conclusion | Investigating, comparing options, or planning a solution |
| `express` | State and support the answer | Writing a conclusion, recommendation, explanation, or article |
| `present` | Match the visual form to the argument | Producing a document, chart, slide deck, or spoken report |
| `full` | Run all modes | A complex decision, complete report, or explicit request for the full method |

Use one mode when it covers the task. Re-enter `analyze` whenever new evidence changes the question or defeats the conclusion.

## Non-triggers

Skip this workflow for:

- A simple factual reply with one verified answer.
- A routine status update or acknowledgement.
- A code-only edit that does not change an explanation, contract, or decision.
- Creative writing where a delayed reveal is the chosen form.
- Mechanical edits with no analytical claim.

When uncertain, decide whether the reader must make a decision or follow a multi-step argument. If not, answer directly. An explicit request for pyramid thinking overrides this exemption.

## Four operations that must not be confused

1. **Grouping answers “How is the information organized?”** Put like with like by cause, implication, structure, or decision use. A group is not yet a conclusion.
2. **Induction answers “What do these findings say together?”** Draw a common insight from related facts and state the similarity that matters.
3. **Insight extraction forms the upper level.** Replace labels such as “three reasons” with a statement that explains what the reasons mean.
4. **Deduction answers “What follows if the premises hold?”** Derive a conclusion through a valid chain and verify each disputed premise.

Apply MECE both when grouping information and when decomposing a problem. It applies only to a declared scope; state partial coverage instead of claiming completeness.

## Frame: Define the problem before analyzing it

Write one sentence that specifies the decision or question, the affected scope, and the desired outcome. Record the audience, constraints, deadline, and what is unknown.

Use SCQA to expose the reader's question:

- Situation. What is the stable context?
- Complication. What changed, conflicts, or threatens that context?
- Question. What must the reader decide or understand?
- Answer. What is the current conclusion, recommendation, or uncertainty?

Distinguish a symptom from the problem to solve. “Activation fell” is an observation. “Which onboarding barrier should we remove to recover activation for new teams?” is an analyzable question.

## Analyze: Group, synthesize, decompose, and test

### 1. Collect and label evidence

Collect only relevant evidence. Label each item as fact, inference, assumption, or unknown. Keep source, scope, and date when they affect interpretation.

### 2. Synthesize bottom-up

Group facts that share a cause, implication, or decision use. Write the insight implied by each group. Repeat until a small set of insights supports one governing conclusion.

Draft the conclusion even when evidence is incomplete. Mark its confidence and the evidence that could change it.

### 3. Decompose top-down

Turn the governing conclusion into an issue tree of independent subquestions. Prefer testable hypotheses when a likely answer exists. Use open questions when the answer is unknown.

For each branch:

- State the question or hypothesis.
- Identify evidence that answers or tests it.
- Specify the analysis or source that will supply it.
- Assign an owner, time box, or next action for shared work.
- Order branches by decision impact and ability to act.

Stop branching when a specific piece of evidence can answer the question. Keep branches at the same level of abstraction.

### 4. Test causes without jumping

For a diagnosis or failure:

- Establish the expected and observed state.
- Separate correlation from a causal mechanism.
- List competing causes, including process, incentives, information, capability, and environment.
- Define observations that would weaken each cause.
- Prefer the explanation that accounts for more evidence and fewer exceptions.

Do not turn the first plausible cause into the conclusion. State what would disprove it.

### 5. Validate a solution

Compare viable alternatives against the same criteria. For the proposed solution:

- Explain the mechanism that addresses the cause.
- Cite evidence that it works in this context.
- Name assumptions that must hold.
- Record cost, risk, dependencies, and reversal path.
- Define the success measure, threshold, observation window, and owner.
- Run a small test or pilot when uncertainty remains.

A recommendation is a claim about expected outcomes. Keep that claim separate from observed results.

## Evidence is a cross-stage obligation

At every mode boundary, ask:

1. Is each central claim supported by a source or described test?
2. Does the evidence cover the stated population, period, environment, and version?
3. Have correlations become causal claims without a mechanism?
4. What evidence would falsify the conclusion, and was it sought?
5. Does the proposed action address the supported cause, with an observable success test?

When evidence conflicts, narrow the claim, gather more evidence, or return to `analyze`. A coherent structure cannot repair a false premise. Never remove counterevidence to preserve the pyramid.

## Structure test

A pyramid has one governing thought at the top. The level below it must respond to the question that thought raises. Every group supports one insight.

Check both directions.

- Vertical Q&A. Read a parent statement, then ask why, how, or what follows. Its children must respond to that exact question. Read the children and infer their parent. If the inferred parent differs, regroup or rewrite.
- Horizontal grouping. Children at the same level must be logically alike, mutually exclusive as a group, and collectively exhaustive for the parent.
- Insight, not label. “Three reasons” is not an insight. State what the reasons mean together.
- Order. Put the most decision-relevant point first unless chronology or another explicit order helps the reader.

### Logical ordering

Choose an order that serves the parent question:

1. Time for stages, history, or a sequence of events.
2. Structure for parts of a system, organization, or object.
3. Rank for priorities, severity, impact, or recommendation strength.
4. Compare for alternatives against the same criteria.
5. Deductive sequence when one claim depends on the preceding claim.

State the ordering principle when several orders are plausible.

## Express: Answer in the reader's order

1. Lead with the conclusion or recommended decision. Include the key condition or uncertainty.
2. Give only enough context to make the conclusion understandable. Use SCQA when the reader needs the problem framed.
3. Present the main arguments in logical order.
4. Place evidence under the argument it supports. Do not make the reader infer why it matters.
5. State assumptions, limitations, and alternatives that could change the decision.
6. End with the action, owner, timing, and success test when a decision is required.
7. Re-run the vertical and horizontal tests after editing.

Use informative headings. A heading should convey the section's message or question, not merely its topic. Prefer “Model inference is the current performance bottleneck” over “Performance analysis” when the evidence supports it.

For a short reply, compress the pyramid into a direct answer plus the minimum support. Do not add a report structure to a simple answer.

## Present: Match visual structure to logical structure

Use a visual only when it answers a question faster than prose. Each visual unit should express one point from the pyramid.

| Form | Rule |
|---|---|
| Document | Headings state findings; body text supplies evidence; section order follows the argument |
| Slides | One governing point per page; the page title states that point |
| Chart | Choose the form for the comparison; title states the takeaway |
| Spoken report | Conclusion first, then reasons; transitions answer the question raised by the previous point |
| Technical report | Sections mirror the problem decomposition; facts, inferences, and recommendations remain separate |

For charts and tables:

- Put the takeaway in the title.
- Choose the chart for the comparison: trend, composition, distribution, relationship, or sequence.
- Label units, period, population, and source.
- Highlight the evidence that supports the argument. Remove decoration.
- Keep visible values consistent with the underlying evidence.
- State the implication below the chart when it is not obvious.
- Use a table for exact comparisons, not to avoid making a decision.

Presentation cannot repair a failed argument. Re-run the structure and evidence checks after visual editing.

## Five-question gate

Answer each question in one line. If an answer is missing, gather evidence, narrow the claim, or state the uncertainty.

1. What problem am I actually trying to solve?
2. Can I state the core conclusion in one sentence?
3. What independent subproblems does it decompose into?
4. What facts/evidence support each argument, and what would contradict them?
5. Is there duplication, omission, or a logical jump?

## Evidence and inference separation

Use explicit labels when the distinction affects the decision.

| Label | Meaning | Example |
|---|---|---|
| Fact | Directly observed or cited evidence | “Six of ten interviewed teams stopped at the import step.” |
| Inference | A conclusion drawn from facts | “The import step is a likely activation barrier.” |
| Assumption | A condition not yet verified | “Teams will complete setup if import becomes optional.” |
| Unknown | Missing evidence | “Whether paid users abandon at the same rate.” |
| Recommendation | A proposed action based on the above | “Test optional import before rebuilding the dashboard.” |

Do not present a small sample as a population result. Do not present a hypothesis as a finding.

## Report and article outlines

For a decision memo, analysis report, or recommendation, read [references/report-template.md](references/report-template.md). For an explanatory or persuasive article, read [references/article-outline.md](references/article-outline.md). Check provenance and adaptations in [references/sources.md](references/sources.md). The five-question gate and workflow are operational adaptations, not verbatim Minto rules.

## Completion check

Deliver only when:

- The problem and governing conclusion are explicit.
- Every branch responds to its parent question.
- Groups are alike, non-overlapping, complete for their scope, and ordered.
- Evidence supports each inference and contradicts plausible alternatives where needed.
- Assumptions and unknowns are visible.
- Include a validation path for the recommendation.
- State the answer before supporting detail.
- The visual structure, when present, matches the thinking structure.
