# Pstack 技能覆盖清单

上游：`8b6f0a1f7f2bb11009816b76701f03ed5ebb56c7`（`backnotprop/pstack`，镜像自 `cursor/plugins/pstack` `aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`）。逐文件 SHA-256 见 [`pstack-skill-coverage.json`](pstack-skill-coverage.json)。

## 结论

60 个上游目录中 59 个已迁入，`poteto-mode` 明确排除。非排除技能共 623 个上游文件，本地无缺失；部分文件因 Lora 权限、模型和宿主覆盖而有意修改。文件级差异见 JSON 的 `files` 数组：`changed=true` 表示有意修改，`missing=true` 表示本地缺失。

2026-12-25 上游对齐审计未发现缺失技能；自基线以来上游变更只涉及模型写入、排除技能、未支持的宿主和仓库元数据，均未迁入，逐项原因见 [`pstack-upstream-sync-20261225.md`](../trace-evals/pstack-upstream-sync-20261225.md)。

| 上游 | 本地 | 状态 | 文件 | 变更 |
|---|---|---|---:|---:|
| `architect` | `architect` | imported | 2 | 1 changed, 0 missing |
| `arena` | `arena` | imported | 2 | 1 changed, 0 missing |
| `automate-me` | `automate-me` | imported | 2 | 1 changed, 0 missing |
| `benchmark-checklist` | `benchmark-checklist` | imported | 2 | 1 changed, 0 missing |
| `blast-radius` | `blast-radius` | imported | 2 | 1 changed, 0 missing |
| `bro` | `bro` | merged | 2 | 2 changed, 0 missing |
| `correct` | `correct` | imported | 2 | 1 changed, 0 missing |
| `create-formal-verification-skill` | `create-formal-verification-skill` | merged | 2 | 2 changed, 0 missing |
| `create-verification-skill` | `create-verification-skill` | imported | 5 | 1 changed, 0 missing |
| `figure-it-out` | `figure-it-out` | imported | 2 | 1 changed, 0 missing |
| `how` | `how` | imported | 2 | 1 changed, 0 missing |
| `in-your-own-words` | `in-your-own-words` | merged | 2 | 2 changed, 0 missing |
| `interrogate` | `interrogate` | imported | 2 | 1 changed, 0 missing |
| `ketchup` | `ketchup` | imported | 2 | 1 changed, 0 missing |
| `ketchup-video` | `ketchup-video` | imported | 2 | 1 changed, 0 missing |
| `maintain-formal-verification-skill` | `maintain-formal-verification-skill` | merged | 2 | 1 changed, 0 missing |
| `maintain-verification-skill` | `maintain-verification-skill` | imported | 2 | 1 changed, 0 missing |
| `make-bot-ui` | `make-bot-ui` | imported | 2 | 1 changed, 0 missing |
| `no-comments` | `no-comments` | imported | 3 | 1 changed, 0 missing |
| `no-prose` | `no-prose` | imported | 2 | 1 changed, 0 missing |
| `poteto-help` | `lora-help` | renamed | 4 | 1 changed, 0 missing |
| `poteto-mode` | `poteto-mode` | excluded | 42 | 0 changed, 42 missing |
| `principle-attack-the-premise` | `principle-attack-the-premise` | imported | 2 | 1 changed, 0 missing |
| `principle-boundary-discipline` | `principle-boundary-discipline` | imported | 2 | 1 changed, 0 missing |
| `principle-build-the-lever` | `principle-build-the-lever` | imported | 2 | 1 changed, 0 missing |
| `principle-encode-lessons-in-structure` | `principle-encode-lessons-in-structure` | imported | 2 | 1 changed, 0 missing |
| `principle-exhaust-the-design-space` | `principle-exhaust-the-design-space` | imported | 2 | 1 changed, 0 missing |
| `principle-experience-first` | `principle-experience-first` | imported | 2 | 1 changed, 0 missing |
| `principle-explain-the-number` | `principle-explain-the-number` | imported | 2 | 1 changed, 0 missing |
| `principle-fix-root-causes` | `principle-fix-root-causes` | imported | 2 | 1 changed, 0 missing |
| `principle-foundational-thinking` | `principle-foundational-thinking` | imported | 2 | 1 changed, 0 missing |
| `principle-guard-the-context-window` | `principle-guard-the-context-window` | imported | 2 | 1 changed, 0 missing |
| `principle-laziness-protocol` | `principle-laziness-protocol` | imported | 2 | 1 changed, 0 missing |
| `principle-make-operations-idempotent` | `principle-make-operations-idempotent` | imported | 2 | 1 changed, 0 missing |
| `principle-migrate-callers-then-delete-legacy-apis` | `principle-migrate-callers-then-delete-legacy-apis` | imported | 2 | 1 changed, 0 missing |
| `principle-minimize-reader-load` | `principle-minimize-reader-load` | imported | 2 | 1 changed, 0 missing |
| `principle-model-the-domain` | `principle-model-the-domain` | imported | 2 | 1 changed, 0 missing |
| `principle-never-block-on-the-human` | `principle-never-block-on-the-human` | imported | 2 | 1 changed, 0 missing |
| `principle-outcome-oriented-execution` | `principle-outcome-oriented-execution` | imported | 2 | 1 changed, 0 missing |
| `principle-prove-it-works` | `principle-prove-it-works` | imported | 2 | 1 changed, 0 missing |
| `principle-redesign-from-first-principles` | `principle-redesign-from-first-principles` | imported | 2 | 1 changed, 0 missing |
| `principle-separate-before-serializing-shared-state` | `principle-separate-before-serializing-shared-state` | imported | 2 | 1 changed, 0 missing |
| `principle-sequence-verifiable-units` | `principle-sequence-verifiable-units` | imported | 2 | 1 changed, 0 missing |
| `principle-subtract-before-you-add` | `principle-subtract-before-you-add` | imported | 2 | 1 changed, 0 missing |
| `principle-test-behavior-not-implementation` | `principle-test-behavior-not-implementation` | imported | 2 | 1 changed, 0 missing |
| `principle-type-system-discipline` | `principle-type-system-discipline` | imported | 2 | 1 changed, 0 missing |
| `recall` | `recall` | imported | 2 | 1 changed, 0 missing |
| `reflect` | `reflect` | imported | 2 | 1 changed, 0 missing |
| `reframe` | `reframe` | merged | 2 | 2 changed, 0 missing |
| `setup-pstack` | `setup-lora-skills` | renamed | 1 | 1 changed, 0 missing |
| `sharpen` | `sharpen` | merged | 2 | 2 changed, 0 missing |
| `show-me-your-work` | `show-me-your-work` | imported | 4 | 1 changed, 0 missing |
| `statechart` | `statechart` | merged | 499 | 18 changed, 0 missing |
| `swarm` | `swarm` | imported | 2 | 1 changed, 0 missing |
| `tdd` | `tdd` | imported | 2 | 1 changed, 0 missing |
| `teach` | `teach` | imported | 2 | 1 changed, 0 missing |
| `technical-writing` | `technical-writing` | imported | 2 | 1 changed, 0 missing |
| `typescript-best-practices` | `typescript-best-practices` | imported | 3 | 1 changed, 0 missing |
| `unslop` | `unslop` | merged | 2 | 1 changed, 0 missing |
| `why` | `why` | imported | 2 | 1 changed, 0 missing |
