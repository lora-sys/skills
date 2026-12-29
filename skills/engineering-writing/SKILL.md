---
name: engineering-writing
description: 以简洁、有据的工程写作起草和改写 PR、Issue、review 评论与技术文档。
disable-model-invocation: true
---

# Engineering writing

Use this skill when you write or revise PRs, Issues, technical documents, code comments, or engineering review comments. Use `unslop` after drafting to remove AI writing patterns.

Before drafting, identify the reader, the decision or action they need, the verified facts, and the unknowns. Lead with the problem or conclusion. Never turn an assumption into evidence.

## Write the description

When you draft or revise a pull request or Issue description, load `skill:why` and `skill:how` in writing mode. If the host hides them, read [why](../why/SKILL.md) and [how](../how/SKILL.md). Use the same evidence for both. Write one account, not two reports.

- **Why** answers two questions. Who has a problem? What does it cost them? Cite the report, decision, or observed behavior. Label any inference.
- **How** shows what happens when the user takes a specific action. For a PR, compare the old and new behavior. For an Issue, compare the actual and expected behavior. Do not present a proposed fix as an observed result.

Use `## Why` and `## How` unless a required template has fields for the same information. A diagram is optional. Do not start a review, delegate work, or publish a draft to write these sections.

## Pull requests

- Follow the repository's title convention. State the problem or user value, not a file inventory.
- Keep the opening to one or two sentences. Explain the problem and the change.
- State the risk tier from the diff and give its reason.
- If no diff is available, mark risk and reversibility unassessed. Do not infer a tier from module names or topic alone.
- Show verification as the command and observed result. Include a before/after when behavior changed.
- State whether the change is easy to reverse and name its affected modules or users.
- If a required fact or artifact is missing, label the draft incomplete and list what you still need. Do not make a blocked draft look ready to submit.
- Omit empty sections and details that the diff already makes clear.

## Issues

- Describe the current behavior and the requested outcome.
- For bugs, include reproduction steps and observed results when known. Mark missing facts as unknown.
- If the reporter did not state the expected behavior, mark it as unknown and ask a specific question before writing acceptance criteria.
- Give acceptance conditions that a person or agent can verify.
- Include scope limits and external constraints when they affect the work.
- Keep reporter evidence separate from codebase evidence and hypotheses.

## Review comments and replies

- Put one concern in each comment. Lead with the finding or answer.
- Cite the relevant code, behavior, check, or reproduction.
- Explain the impact and name a concrete next action or question.
- Use the repository's severity terms. Distinguish verified defects from uncertain concerns.
- Remove vague style preferences, generic praise, and status narration.
- Follow the active workflow's authorization rules before posting or resolving a comment.

## Technical documents and code comments

- Write for a named reader and a concrete task or decision.
- Record the reason, contract, constraints, and verification method when they help a future reader.
- Use headings for separate topics, numbered steps for procedures, and bullets for unordered items.
- Use code comments to explain intent or invariants that the code does not show. Do not restate obvious operations.
- Keep terms consistent. Preserve exact API, product, and domain names.

## English technical writing check

ASD-STE100 is a controlled-English standard with writing rules and an approved dictionary. Apply these six STE-inspired checks to English technical writing, including engineering comments and the text of pull requests and Issues.

For the current official issue and scope, see the [ASD-STE100 FAQ](https://www.asd-ste100.org/STE_faq.html).

1. Use short, complete sentences. Split a sentence when it combines unrelated facts or steps.
2. Keep one fact or action in each sentence. Use a list for a sequence.
3. Use active voice when you know who acts. Write procedures as direct instructions.
4. Use one clear term for each concept. Use simple words when they preserve the meaning.
5. Keep noun groups clear. Do not remove articles to make a sentence shorter.
6. Name the subject when `this`, `that`, or `it` could refer to more than one thing.

Use at least five of the six checks as the internal 80% target for English technical prose. Regardless of the score, correct factual errors and unsafe instructions. Supply missing evidence and clarify ambiguous references or acceptance conditions.

The score does not measure ASD-STE100 compliance. A full compliance check requires the current official rules, dictionary, and a qualified review. Do not score Chinese text against the English standard.
