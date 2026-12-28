# Pstack 技能覆盖清单

上游：`8b6f0a1f7f2bb11009816b76701f03ed5ebb56c7`（`backnotprop/pstack`，镜像自 `cursor/plugins/pstack` `aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`）。逐文件 SHA-256 见 [`pstack-skill-coverage.json`](pstack-skill-coverage.json)。

## 结论

60 个上游目录中 59 个已迁入，`poteto-mode` 明确排除。2026-12-28 精简后，24 个 `principle-*` 与 `typescript-best-practices` 并入 `engineering-principles`，`architect` 并入 `architecture-design`，`bro` 并入 `in-your-own-words`，`automate-me`、`reflect`、`tdd` 并入 `lora-mode`，`interrogate` 并入 `council`，`benchmark-checklist` 并入 `debug`；这些行的状态为 `consolidated`，内容保存在合并目标的对应文件。`ketchup`（含 `ketchup-video`）与 `make-bot-ui` 已移除，状态为 `removed`。已迁入或合并技能共 623 个上游文件，本地无缺失；部分文件因 Lora 权限、模型和宿主覆盖而有意修改。文件级差异见 JSON 的 `files` 数组：`changed=true` 表示有意修改，`missing=true` 表示本地缺失。

2026-12-25 上游对齐审计未发现缺失技能；自基线以来上游变更只涉及模型写入、排除技能、未支持的宿主和仓库元数据，均未迁入，逐项原因见 [`pstack-upstream-sync-20261225.md`](../trace-evals/pstack-upstream-sync-20261225.md)。

| 上游 | 本地 | 状态 | 文件 | 变更 |
|---|---|---|---:|---:|
| `architect` | `architecture-design` | consolidated | 2 | 2 changed, 0 missing |
| `arena` | `arena` | imported | 2 | 1 changed, 0 missing |
| `automate-me` | `lora-mode` | consolidated | 2 | 2 changed, 0 missing |
| `benchmark-checklist` | `debug` | consolidated | 1 | 1 changed, 0 missing |
| `blast-radius` | `blast-radius` | imported | 2 | 1 changed, 0 missing |
| `bro` | `in-your-own-words` | consolidated | 2 | 2 changed, 0 missing |
| `correct` | `correct` | imported | 2 | 1 changed, 0 missing |
| `create-formal-verification-skill` | `create-formal-verification-skill` | merged | 2 | 2 changed, 0 missing |
| `create-verification-skill` | `create-verification-skill` | imported | 5 | 1 changed, 0 missing |
| `figure-it-out` | `figure-it-out` | imported | 2 | 1 changed, 0 missing |
| `how` | `how` | imported | 2 | 1 changed, 0 missing |
| `in-your-own-words` | `in-your-own-words` | merged | 2 | 2 changed, 0 missing |
| `interrogate` | `council` | consolidated | 1 | 1 changed, 0 missing |
| `ketchup` | — | removed | 0 | 0 changed, 0 missing |
| `ketchup-video` | — | removed | 0 | 0 changed, 0 missing |
| `maintain-formal-verification-skill` | `maintain-formal-verification-skill` | merged | 2 | 1 changed, 0 missing |
| `maintain-verification-skill` | `maintain-verification-skill` | imported | 2 | 1 changed, 0 missing |
| `make-bot-ui` | — | removed | 0 | 0 changed, 0 missing |
| `no-comments` | `no-comments` | imported | 3 | 1 changed, 0 missing |
| `no-prose` | `no-prose` | imported | 2 | 1 changed, 0 missing |
| `poteto-help` | `lora-help` | renamed | 4 | 2 changed, 0 missing |
| `poteto-mode` | `poteto-mode` | excluded | 42 | 0 changed, 42 missing |
| `principle-attack-the-premise` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-boundary-discipline` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-build-the-lever` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-encode-lessons-in-structure` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-exhaust-the-design-space` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-experience-first` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-explain-the-number` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-fix-root-causes` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-foundational-thinking` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-guard-the-context-window` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-laziness-protocol` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-make-operations-idempotent` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-migrate-callers-then-delete-legacy-apis` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-minimize-reader-load` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-model-the-domain` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-never-block-on-the-human` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-outcome-oriented-execution` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-prove-it-works` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-redesign-from-first-principles` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-separate-before-serializing-shared-state` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-sequence-verifiable-units` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-subtract-before-you-add` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-test-behavior-not-implementation` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `principle-type-system-discipline` | `engineering-principles` | consolidated | 2 | 1 changed, 0 missing |
| `recall` | `recall` | imported | 2 | 1 changed, 0 missing |
| `reflect` | `lora-mode` | consolidated | 2 | 2 changed, 0 missing |
| `reframe` | `reframe` | merged | 2 | 2 changed, 0 missing |
| `setup-pstack` | `setup-lora-skills` | renamed | 1 | 1 changed, 0 missing |
| `sharpen` | `sharpen` | merged | 2 | 2 changed, 0 missing |
| `show-me-your-work` | `show-me-your-work` | imported | 4 | 1 changed, 0 missing |
| `statechart` | `statechart` | merged | 499 | 18 changed, 0 missing |
| `swarm` | `swarm` | imported | 2 | 1 changed, 0 missing |
| `tdd` | `lora-mode` | consolidated | 2 | 2 changed, 0 missing |
| `teach` | `teach` | imported | 2 | 1 changed, 0 missing |
| `technical-writing` | `technical-writing` | imported | 2 | 1 changed, 0 missing |
| `typescript-best-practices` | `engineering-principles` | consolidated | 3 | 2 changed, 0 missing |
| `unslop` | `unslop` | merged | 2 | 2 changed, 0 missing |
| `why` | `why` | imported | 2 | 1 changed, 0 missing |
