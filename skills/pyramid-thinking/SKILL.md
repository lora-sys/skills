---
name: pyramid-thinking
description: "Structure complex analysis and conclusion-first communication with the Pyramid Principle. Use for reports, articles, decision memos, proposals, investigations, diagnoses, recommendations, presentations, or answers that need a governing conclusion, MECE branches, logical grouping, and evidence. Triggers include 'pyramid principle', 'MECE', 'SCQA', 'conclusion first', 'structure this analysis', 'why is this happening', and 'what should we do'. Not for simple factual replies, routine status updates, or code-only edits with no explanatory deliverable."
---

# Pyramid thinking

Turn scattered facts into one defensible conclusion, then lead the reader to it.

The method has three directions:

- Think bottom-up. Group facts, draw insights, and keep grouping until a conclusion emerges.
- Analyze top-down. Break the conclusion or decision into independent questions that evidence can answer.
- Express top-down. State the conclusion first. Support it with grouped arguments and evidence.

These directions are iterative. If evidence defeats the conclusion, revise it. Do not defend it because it appeared first.

## Lora runtime overrides

- Follow `skill:lora-mode` for routing, permissions, evidence, and completion. It overrides conflicting defaults.
- Use the active host model, cost, reasoning, review budget, and delegation limits. Do not switch models for this method.
- Use repository evidence and the user's facts. Do not invent numbers, sources, certainty, or approvals to complete a pyramid.
- This skill changes reasoning and expression, not authorization. Do not commit, push, publish, deploy, or write outside the assigned scope.
- A concise answer that passes the gate is enough. Do not expose the full worksheet unless the reader needs it.
- Use `skill:show-me-your-work` when the active workflow requires a decision trail. Keep that trail outside the deliverable unless requested.

## Non-triggers

Skip this workflow for:

- A simple factual reply with one verified answer.
- A routine status update or acknowledgement.
- A code-only edit that does not change an explanation, contract, or decision.
- Creative writing where a delayed reveal is the chosen form.
- Mechanical edits with no analytical claim.

When uncertain, ask whether the reader must make a decision or follow a multi-step argument. If not, answer directly.

## The structure test

A pyramid has one governing thought at the top. The level below it must respond to the question that thought raises. Every group supports one insight.

Check both directions.

- Vertical Q&A. Read a parent statement, then ask why, how, or what follows. Its children must respond to that exact question. Read the children and infer their parent. If the inferred parent differs, regroup or rewrite.
- Horizontal grouping. Children at the same level must be logically alike, mutually exclusive as a group, and collectively exhaustive for the parent. MECE means no overlap and no missing part of the stated scope.
- Insight, not label. "Three reasons" is not an insight. State what the reasons mean together, such as "Adoption is limited by setup cost, unclear value, and weak team habits."
- Order. Put the most decision-relevant point first unless chronology or another explicit order helps the reader.

MECE applies to a defined scope. Say when a branch is partial or when an "other" category needs evidence.

## Inductive and deductive grouping

Use the relationship that fits the argument.

| Form | Lower level | Parent | Test |
|---|---|---|---|
| Inductive | Closely related findings or examples | An insight drawn from their similarity | Does the parent explain why these findings belong together? |
| Deductive | Premises in a logical chain | A conclusion that follows if all premises are true | Is each step valid? Is a contested premise supported? |

Do not mix both forms in one group without making the relationship explicit. Do not call a list of topics induction.

### Logical ordering

Choose an order that serves the parent question:

1. Time for stages, history, or a sequence of events.
2. Structure for parts of a system, organization, or object.
3. Rank for priorities, severity, impact, or recommendation strength.
4. Compare for alternatives against the same criteria.
5. Deductive sequence when one claim depends on the preceding claim.

State the ordering principle when several orders are plausible.

## Thinking workflow

### 1. Define the problem before analyzing it

Write one sentence that specifies the decision or question, the affected scope, and the desired outcome. Record the audience, constraints, deadline, and what is unknown.

Use SCQA to expose the reader's question:

- Situation. What is the stable context?
- Complication. What changed, conflicts, or threatens that context?
- Question. What must the reader decide or understand?
- Answer. What is the current conclusion, recommendation, or uncertainty?

Distinguish a symptom from the problem to solve. "Activation fell" is an observation. "Which onboarding barrier should we remove to recover activation for new teams?" is an analyzable question.

### 2. Synthesize bottom-up

Collect only relevant evidence. Label each item as fact, inference, assumption, or unknown.

Group facts that share a cause, implication, or decision use. Write the insight implied by each group. Repeat until a small set of insights supports one governing conclusion.

Draft the conclusion even when evidence is incomplete. Mark its confidence and the evidence that could change it.

### 3. Decompose top-down

Turn the governing conclusion into an issue tree of independent subquestions. Prefer testable hypotheses when a likely answer exists. Prefer open questions when the answer is unknown.

For each branch, specify:

- The question or hypothesis.
- The evidence needed to answer or test it.
- The analysis or source that will supply it.
- The owner, time box, or next action when work is shared.
- The priority based on decision impact and ability to act.

Stop branching when a specific piece of evidence can answer the question. Keep branches at the same level of abstraction.

### 4. Analyze causes without jumping

For a diagnosis or failure:

- Establish the expected and observed state.
- Separate correlation from a causal mechanism.
- List competing causes, including process, incentives, information, capability, and environment.
- Define observations that would weaken each cause.
- Prefer the explanation that accounts for more evidence and fewer exceptions.

Do not turn the first plausible cause into the conclusion. State what would disprove it.

### 5. Validate a solution

Compare viable alternatives against the same criteria. For the proposed solution, specify:

- The mechanism by which it addresses the cause.
- Evidence that it works in this context.
- Assumptions that must hold.
- Cost, risk, dependencies, and reversal path.
- Success measure, threshold, observation window, and owner.
- A small test or pilot when uncertainty remains.

A recommendation is a claim about expected outcomes. Keep that claim separate from observed results.

### 6. Run the five-question gate

Answer each question in one line. If an answer is missing, gather evidence, narrow the claim, or state the uncertainty.

1. What problem am I actually trying to solve?
2. Can I state the core conclusion in one sentence?
3. What independent subproblems does it decompose into?
4. What facts/evidence support each argument?
5. Is there duplication, omission, or a logical jump?

Then check that the conclusion still follows from the evidence. A coherent structure cannot repair a false premise.

## Expression workflow

1. Lead with the conclusion or recommended decision. Include the key condition or uncertainty.
2. Give only enough context to make the conclusion understandable. Use SCQA when the reader needs the problem framed.
3. Present the main arguments in logical order.
4. Place evidence under the argument it supports. Do not make the reader infer why it matters.
5. State assumptions, limitations, and alternatives that could change the decision.
6. End with the action, owner, timing, and success test when a decision is required.
7. Re-run the vertical and horizontal tests after editing.

Use informative headings. A heading should convey the section's message or question, not merely its topic. Prefer `Setup cost is the largest onboarding barrier` over `Onboarding`.

For a short reply, compress the pyramid into a direct answer plus the minimum support. Do not add a report structure to a simple answer.

## Evidence and inference separation

Use explicit labels when the distinction affects the decision.

| Label | Meaning | Example |
|---|---|---|
| Fact | Directly observed or cited evidence | "Six of ten interviewed teams stopped at the import step." |
| Inference | A conclusion drawn from facts | "The import step is a likely activation barrier." |
| Assumption | A condition not yet verified | "Teams will complete setup if import becomes optional." |
| Unknown | Missing evidence | "Whether paid users abandon at the same rate." |
| Recommendation | A proposed action based on the above | "Test optional import before rebuilding the dashboard." |

For every central claim, cite its source or describe the test. Include scope and date when they affect interpretation. Do not present a small sample as a population result. Do not present a hypothesis as a finding.

## Charts and tables

Use a visual only when it answers a question faster than prose.

- Put the takeaway in the title.
- Choose the chart for the comparison: trend, composition, distribution, relationship, or sequence.
- Label units, period, population, and source.
- Highlight the evidence that supports the argument. Remove decoration.
- Keep visible values consistent with the underlying evidence.
- State the implication below the chart when it is not obvious.
- Use a table for exact comparisons, not to avoid making a decision.

## Report and article outlines

Read [references/report-template.md](references/report-template.md) when preparing a decision memo, analysis report, or recommendation.

Read [references/article-outline.md](references/article-outline.md) when writing an explanatory or persuasive article.

Read [references/sources.md](references/sources.md) when checking the framework's provenance or adapting it. The five-question gate and workflow are operational adaptations, not verbatim Minto rules.

## Completion check

Deliver only when:

- The problem and governing conclusion are explicit.
- Every branch responds to its parent question.
- Groups are alike, non-overlapping, complete for their scope, and ordered.
- Evidence supports each inference and contradicts plausible alternatives where needed.
- Assumptions and unknowns are visible.
- The recommendation has a validation path.
- The opening states the answer before the supporting detail.
