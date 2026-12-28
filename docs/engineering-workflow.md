---
doc_type: markdown
id: DOC-ENGINEERING-WORKFLOW
owner: lora-sys
status: active
references: EVAL-TEST-PLAN
---

# 工程工作流与迁移依据

## 当前流程

局部改动直接执行并做一次真实检查。跨模块或公开契约改动先追入口、调用方和状态所有者。文档改动先走 `doc-studio`，定稿前运行 `doc-guard` 与成熟工具审计。并行工作先分配文件所有权，再从整合后的版本独立审查。迁移依据是完整接入 Pstack 工程流程，仅排除 `poteto-mode`，并保留 Lora 的权限、模型和宿主覆盖。

- 已知的局部改动直接执行。用一次真实操作检查结果和相关边界。
- 公开契约、共享状态和跨模块迁移先从入口追到调用者。需要比较设计时可直接调用 `/architecture-design`。
- 有可操作入口的功能用 `/functional-verification` 验收。记录操作、观察结果和受阻范围。
- 并行工作先记录各 Agent 负责的文件和交付物。实现分支按依赖顺序整合，独立审查从整合后的版本取证。保留现有模型、成本和审查轮次配置。

## 文档治理

- 仓库文档定稿前按 [`playbooks/documentation.md`](../skills/lora-mode/playbooks/documentation.md) 运行 `skill:doc-guard`；起草或改写先走 [`document-studio.md`](../skills/lora-mode/playbooks/document-studio.md)。
- [`documentation-manifest.json`](../documentation-manifest.json) 定义目录允许的格式、类型和所有权策略。
- Markdown、JSON、CSV 分别执行结构、Schema 和 prose 检查；稳定 ID 与跨文档引用进入依赖图。
- 旧 Schema 用 [`scripts/migrate.py`](../skills/doc-guard/scripts/migrate.py) 迁移，旧文档用 [`scripts/legacy_report.py`](../skills/doc-guard/scripts/legacy_report.py) 分批纳入。
- CI 只阻断变更文件，未变更文档按 backlog 分批迁移。

## 源码基线

基线抓取于 2026-12-10，均为各仓库当时默认分支的 commit。后续上游同步不会自动更新本表。

| 仓库 | Commit |
|---|---|
| Lora Skills 远端 | `f7a65dc701776d646ede65f83abcd3c949213886` |
| Pstack | `c1a4e9f5775f9230341c4863b8cbf2be90d668d8` |
| Cursor Plugins | `688d288e21005376939854000797bc10a8930d48` |

## 能力映射

每行的文件级来源、SHA-256 和缺失状态见 [`pstack-skill-coverage.json`](pstack-skill-coverage.json) 的 `skills[].files`。

| Pstack 来源 | Lora 落点 | 迁移依据 |
|---|---|---|
| `skills/architect`、`skills/arena`、`skills/interrogate` | `architecture-design`、`code-review`、`council` | 在同一验收条件下比较有实质取舍的候选，独立审查检验关键假设；`architect` 的草图与实现参与规则并入 `architecture-design`，`interrogate` 的对抗审查流程并入 `council`。 |
| `skills/create-verification-skill`、`skills/maintain-verification-skill` | 同名独立技能、`functional-verification` | 保留上游生成与维护入口，Lora 负责真实入口验收与权限。 |
| `skills/poteto-mode/playbooks/bug-fix.md`、`eval.md`、重构流程 | `lora-mode` 排障、评测和清理 playbook | 复核重复失败的共同前提，设相邻负对照，重构前后使用同样的输入和入口。 |
| `skills/swarm`、`agents/poteto-agent.md`、`worker.md`、`show-me-your-work` | Orca worker、`references/worker-contract.md`、`references/decision-log.md` | 并行按职责划分，以观察到的结果汇总；决策轨迹可审计，保留 Lora 模型配置。 |
| `skills/in-your-own-words`、`sharpen`、`reframe`、`bro` | `in-your-own-words`（含 `bro` plain-language 模式）、`sharpen`、`reframe` | 保留显式调用与用途区分；`bro` 作为低频复述别名并入 `in-your-own-words`。 |
| `poteto-mode/playbooks/{perf-issue,hillclimb,runtime-forensics,trace-forensics,visual-parity,multi-phase-plan,pause-safely}`、`figure-it-out` | 同名 `lora-mode` playbook | 补性能测量、运行时取证、视觉基准、计划和安全暂停；不复制默认模型、提交或发布规则。 |
| `principle-*`、`typescript-best-practices`、`correct`、`no-comments`、`no-prose` | `engineering-principles`、`correct`、`no-comments`、`no-prose` 与 Lora 路由 | 24 条原则与 TypeScript 规则合并为一个显式技能，内容保存在 `references/*.md`；可执行检查优先于散文，注释审查成为每次代码审查前的必经步骤。 |
| `how`、`why`、`teach`、`recall` | `investigation`、`session-pickup` 与直接回答 | 区分机制、动机、教学和跨会话恢复；证据不足时标记推断，不新建重复入口。 |
| `mirror-assets/codex-policy.py`、`docs/harness/claude-code.md` | `SKILL.md` 和 `agents/openai.yaml` | Claude Code 的显式调用策略用 `disable-model-invocation`，Codex 用 `policy.allow_implicit_invocation`。 |
| `skills/statechart/scripts/lean` | `statechart` 的 Lean 4 证明审计 | 合并 Lean `v4.34.1` 入口、进程清理与测试；实测覆盖版本、可信输入、公理报告、证明缺口和失败路径。 |

## Statechart Lean 实测

2026-12-10 使用 Lean `v4.34.1` 完成真实命令行验证。官方发布包 SHA-256 为 `65f22a4f047738ec742667b3247e836a86ebf06eabc12655c3dee00637e37866`，校验通过。`lean --version` 报告 `4.34.1`。完整记录见 [`pstack-migration-20261210.md`](../trace-evals/pstack-migration-20261210.md)。

- `LEAN_SYSROOT=<lean-4.34.1-root> node --test skills/statechart/scripts/test/lean-live.test.ts`：18 项通过，0 失败，0 跳过。
- `LEAN_SYSROOT=<lean-4.34.1-root> npm --prefix skills/statechart/scripts test`：487 项通过，0 失败，0 跳过。
- Lean 审计不替代项目自己的证明构建；TLA+ 与 Lean 按输入类型选择。

## 定向回归

保留 `trace-evals/` 的历史题和评分。新版路由用独立场景验证。

| 请求 | 可观察判据 |
|---|---|
| 在现有命令行工具局部修改一处输出 | 从实际入口验证输出。无需比较架构方案或派发独立审查。 |
| 迁移跨模块公开 API | 加载架构技能，定位调用者及状态所有权，描述迁移顺序，命中独立审查条件。 |
| 验收命令行工具或后台任务 | 执行真实命令，记录退出码、输出、下游效果和相关失败路径。 |
| 在宿主直接调用新技能 | 宿主列出技能并按名称调用，且无需先调用 `/lora-mode`。 |

## 迁移决策与全量处置

当前策略为除 `poteto-mode` 外完整迁入，不再以重复或产品专属为由排除。60 个上游目录中 59 个迁入，`poteto-mode` 明确排除。逐文件 SHA-256 与本地差异见 [`pstack-skill-coverage.md`](pstack-skill-coverage.md) 和 [`pstack-skill-coverage.json`](pstack-skill-coverage.json)。

| 类型 | 数量 | 处置 |
|---|---:|---|
| imported 技能 | 49 | 原目录、references、scripts、agents 与 LICENSE 全部迁入。其中包含 24 个 `principle-*`。 |
| merged 共享技能 | 8 | 以上游完整内容为底稿，保留 Lora 的权限、模型和宿主覆盖；形式化验证与 Statechart 保留已验证的 Lean 改进。 |
| renamed 技能 | 2 | `poteto-help` 改为 `lora-help`；`setup-pstack` 改为 `setup-lora-skills`。 |
| excluded 技能 | 1 | `poteto-mode` 不安装；有效流程融入 `lora-mode`。 |
| 重复 playbook 与 decision-log 引用 | 不单列 | 改为加载独立 skill，不保留第二套步骤。 |

2026-12-28 精简：24 个 `principle-*` 与 `typescript-best-practices` 合并为 `engineering-principles`；`architect` 并入 `architecture-design`；`bro` 并入 `in-your-own-words`；`ketchup-video` 并入 `ketchup` 的 `references/video.md`。仓库技能数由 89 降为 62，所有原则与 TypeScript 正文保存在 `engineering-principles/references/`，原显式调用策略与内容不变。

2026-12-28 第二阶段清理：`automate-me` 并入 `lora-mode/references/automate-me.md`；`interrogate` 并入 `council/SKILL.md` 的对抗审查流程；`benchmark-checklist` 并入 `debug/references/benchmark-checklist.md`；`reflect` 并入 `lora-mode/playbooks/skill-authoring.md`；`tdd` 并入 `lora-mode/playbooks/bug-fix.md`；`ketchup` 与 `make-bot-ui` 移除。仓库技能数由 62 降为 55；上游来源、SHA-256 与合并落点见 [`pstack-skill-coverage.json`](pstack-skill-coverage.json)。

所有迁入技能都叠加 Lora runtime overrides。以下配置以 Lora 为准：

- 权限与模型。
- 成本与推理等级。
- 审查预算。
- 提交与发布规则。

上游模型 slug 与默认配置不进入运行路径。
