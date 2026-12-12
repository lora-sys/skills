---
doc_type: markdown
id: DOC-SKILLS-DOC-STUDIO-REFERENCES-RUBRIC-MD
owner: lora-sys
status: active
---

# Document quality rubric

Score each dimension 0-4. 0 = absent or harmful; 1 = major problems; 2 = uneven but usable; 3 = professional and clear; 4 = exemplary.

- conclusion_first: The main answer, result, decision, or requirement appears before background.
- structure: Sections match the document-type contract and reader task.
- logical_progression: Claims, reasons, and consequences connect without unexplained jumps.
- emphasis: Critical risks, decisions, actions, and limits stand out; trivia recedes.
- evidence: Claims have source-backed facts, examples, tests, or citations.
- redundancy_fluff: Every sentence adds information or necessary framing.
- fact_preservation: Numbers, identifiers, negations, scope, modality, exceptions, and uncertainty match the source.
- reader_task_completion: The stated reader can complete the task from the document.

## Contracts

- PRD: Problem, Goals, Non-goals, Acceptance criteria.
- ADR: Context, Decision, Consequences.
- Plan: Goal, Scope, Steps, Verification.
- Technical explanation: Purpose, Mechanism, Example, Caveats.
- Rules/policy: Scope, Rule, Exceptions, Enforcement.
- Report: Result, Method, Evidence, Limitations.

## Hard failures

Critical fact loss, contradiction, unsupported claim, invented fact, removed exception, weakened mandatory language, or ambiguity that changes a decision.

## Pilot thresholds

- C minus B at least +0.35 on the six-dimension communication composite, with bootstrap 95% CI excluding 0.
- At least 8 of 12 documents favor C; no drop over 0.5 without source-backed adjudication.
- D minus C at most 0.50; no dimension gap over 0.75.
- Fact retention at least 95%; zero critical fact losses.
- Reader-task accuracy at least 90%; no condition regression over 10%.
- False-positive rate at most 10%; clean-control pass at least 90%.
- Two human judges with within-one agreement at least 0.67 and ICC at least 0.70.

Model judges can support iteration but do not satisfy the human-judge threshold.
