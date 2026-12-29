# PR risk and review policy

Read this from `playbooks/pr-open.md`, `playbooks/pr-review.md`, `playbooks/pr-babysit.md`, and `playbooks/takeover.md`. Classify risk from the changed behavior, affected modules, consumers, and reversibility. Do not lower a tier because the author is trusted. If evidence is incomplete, use the higher tier.

| Tier | Typical changes | Review depth |
|---|---|---|
| Low | Documentation, copy, isolated tests, or additive behavior behind a disabled flag | Focused checks and the normal independent Spec / Standards review |
| Medium | Ordinary behavior, API, component, or cross-module changes | Focused unit and consumer-path checks, plus the normal independent review |
| High | Authentication, access control, secrets, billing, private data, destructive migrations, concurrency, CI/CD, release, deployment, installers, or shared invariants with broad impact | Focused integration, security, and recovery checks; add one independent risk-focused review when available; require explicit human authorization to merge. In `full-send`, the user's explicit authorization on this PR satisfies that gate unless repository rules require a separate GitHub review. Never bypass required reviews or branch protection. Without `full-send` or another verifiable human authorization, stop before merge and ask for one |

A test-only change that weakens a gate is High risk. Add `Risk: <tier> (<reason>)` to the PR description. An agent's review does not count as human authorization. `full-send` supplies user authorization to merge, but it does not bypass branch protection or repository-required GitHub reviews.

When repository rules require an approving review, the `full-send` merge gate also verifies that a counted `APPROVED` review's `commit_id` matches the current PR head SHA. Treat approval on an older head as outstanding even if `reviewDecision` still says `APPROVED`; re-read reviews after every head change and wait for a current-head approval.

## Findings and convergence

- Report a finding only when the diff introduces or worsens a concrete failure. Cite the changed file and line, a realistic trigger, the effect, and a repair.
- Filter style preferences, unsupported guesses, duplicate reports, and findings that tooling already enforces. Label a confirmed pre-existing defect as pre-existing; do not attribute it to this change.
- Keep uncertainty explicit. Do not request changes for an unverified suspicion.
- Use the shared round budget in `playbooks/pr-open.md`. After three rounds without convergence, reconsider the design. Later rounds inspect changed hunks and unresolved findings only; do not repost a finding without new evidence.

Sources: [Anthropic's code review process](https://claude.dev/blog/solving-code-review-at-anthropic/) and [t3dotgg/tstack takeover](https://github.com/t3dotgg/tstack/blob/main/skills/takeover/SKILL.md).
