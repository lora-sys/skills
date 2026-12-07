# Specialized routes

Load this matrix when a task is specialized, spans workflows, or does not match the common routes in `SKILL.md`.

| Task | Route |
|---|---|
| UI direction, visual refinement, throwaway prototype | `playbooks/ui-design.md`, `playbooks/visual-refinement.md`, `playbooks/prototype.md` |
| Iterative quality optimization against a target or score | `playbooks/goal-eval.md` |
| Testing a skill behavior change | `playbooks/eval.md` |
| “Why” about an error, crash, regression, or behavior mismatch | `playbooks/bug-fix.md` |
| Bug or root-cause fix inside the lora-mode workflow | `playbooks/bug-fix.md`, which loads `skill:debug`; call `skill:debug` directly only for standalone root-cause work or when lora-mode is unavailable |
| “Why” about a mechanism or design choice, with no defect | Answer directly; use `playbooks/investigation.md` when evidence gathering is needed |
| Explicitly checking what a diff could break outside its changed lines | `references/blast-radius.md` |
| Code feature, bug fix, or refactor with a source-backed concurrency, idempotency, invariant, consistency, resource, or authorization risk | Run the light property screen, then `references/verification-routing.md`; reuse a covering project check before creating one |
| Concurrent RSI training schedule with source-backed claim/lease, expiry, retry/reassignment, and completion transitions | When event order can violate capacity/ownership and tests only force selected schedules, create or maintain a finite model check alongside implementation regressions |
| Training quality, learning-rate, or model-parameter optimization | Controlled experiment/model evaluation with baseline, seeds, and held-out metric; no formal proof of a quality optimum |
| Multiplayer trades, inventory, balances, reservations, or ownership transitions | State-machine/property checks for conservation, uniqueness, and valid transitions; add concurrency/model checks only when the source exposes that risk |
| Pure game animation, asset, copy, documentation, or isolated presentation change | Existing visual/runtime/content checks; no formal route without a changed state or safety property |
| Refactor touching source covered by a project-local verification skill | `skill:maintain-formal-verification-skill` |
| Browser, desktop, document, or spreadsheet work | Read `references/platform-capabilities.md`, then load only the matching available skill/tool |
| Concurrency, retries, protocols, or state transitions with an invariant ordinary tests cannot cover | `references/formal-verification.md`; use formal verification selectively, not for routine PR/Issue maps |
| Remote installs, tests, or service checks | `skill:remote-dev` if installed; pure checks go direct, code changes stay local then hand off |
| Refresh or assess an older PR | `skill:modernize`; use `playbooks/takeover.md` when the request is to take responsibility for inherited work |
| Explicit multi-provider review | `skill:council`; single-round ordinary review uses `skill:code-review`; multi-round iterative review uses `skill:review-loop` |
| Teaching HTML, publishing, static-site release | `playbooks/teaching-page.md`, `playbooks/publish.md`, `playbooks/static-site-release.md` |
| Skill authoring | `playbooks/skill-authoring.md` |
| Image generation, GitHub solution search | Direct skill: `skill:lora-visual` / `skill:generate-image`, `skill:github-gem-seeker` |
| Resume an interrupted task; unattended long task; skill reflection | `playbooks/session-pickup.md`, `playbooks/autonomous-run.md`, `playbooks/reflect.md` |
| Comment cleanup ("注释清理", "清理注释", "no-comment", "comment-review") | `references/comment-review.md` |
| Code, comments, docs, dead code, or useless abstractions to clean | `playbooks/code-cleanup.md`; a feature PR's local cleanup stays in `playbooks/pr-open.md` |
| Stale or duplicated AGENTS.md, skill text, rules, or other agent-facing docs | `playbooks/code-cleanup.md` documentation loop; `playbooks/reflect.md` only decides when to enter |
| Merged PR, or a request to clean worktrees, branches, caches, or local work traces | `playbooks/post-merge-cleanup.md` |

## Dispatch boundaries

Visible Web/HTML deliverables—including a single teaching page or standalone HTML file—first enter `skill:lora-mode`, then use `playbooks/teaching-page.md` or `playbooks/web-feature.md`; `skill:interactive-teaching-page`, `skill:html-communication`, `skill:oil-ui`, and `skill:oil-frontend` are downstream methods, not bypasses. A standalone image asset (not a Web page or interface) in ≤2 files with no shared-structure change may go directly to `skill:lora-visual` or `skill:generate-image`. Use a playbook when work spans files, shared structure, debugging, or downstream handoffs. Outcome improvement against a target → `playbooks/goal-eval.md`; bugs and spec-only changes keep their normal routes.

Open-source solution search → `skill:github-gem-seeker`. For a mixed request, route by the final deliverable and follow explicit playbook handoffs. Keep the active route across same-task messages. For a real bug, loading both this skill and `skill:debug` is acceptable; failing to load `skill:debug` is the failure. If no route fits, choose the nearest playbook and state the assumption. Browser, desktop, or office-file tasks → read `references/platform-capabilities.md`; skip it for ordinary repository work.

Use only skills and tools available in the target agent environment. Do not assume a platform-specific tool exists because another runtime uses it.
