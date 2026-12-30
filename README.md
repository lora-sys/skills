# 个人 Agent Skills

这套技能帮你在 Claude Code、Codex 和 OpenCode 里构思产品、设计架构、写代码和验证改动。

<p align="center">
  <img src="./assets/readme/hero.jpg" width="100%" alt="Lora Skills 的个人 Agent Skills 集合">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3da639?style=flat-square"></a>
  <a href="https://github.com/lora-sys/skills/actions/workflows/skill-governance.yml"><img alt="checks" src="https://img.shields.io/github/actions/workflow/status/lora-sys/skills/skill-governance.yml?branch=main&style=flat-square&label=checks"></a>
  <a href="docs/skills-catalog.md"><img alt="skills" src="https://img.shields.io/github/directory-file-count/lora-sys/skills/skills?type=dir&style=flat-square&label=skills"></a>
</p>

## 安装提示词

**要用 `lora-mode` 的完整流程，建议安装全部技能。** 它开场时用 `in-your-own-words` 复述需求，之后再按任务调用其他技能。只装 `lora-mode` 会缺少这些配套技能。

把下面的提示词复制给当前编程助手。只用单项技能时，可以把“全部技能”换成[技能名](docs/skills-catalog.md)。

```text
请用 npx skills add lora-sys/skills 给当前编程助手全局安装全部技能。
先确认 Node.js 版本至少为 22.20，并识别当前助手。遇到同名的本地修改先问我。
安装后用 npx skills list --global 核对结果，告诉我怎么调用。保留现有模型和启动设置。
```

## 开发阶段速查表

在 Claude Code 输入 `/brainstorm`，在 Codex 输入 `$brainstorm`。不知道技能名时，向 `lora-help` 描述想做的事，或查[专项路由表](skills/lora-mode/references/routing-matrix.md)。

如果助手没列出某个已安装的技能，可以点名让它读取该技能的 `SKILL.md`。想确认执行情况时，直接问：“这次用了哪些技能？是怎么加载的？”

只有点名 `lora-mode` 才会启动完整流程。表中的箭头指向它的内置步骤。[允许自主调用的技能](skills/lora-mode/references/host-adapters.md#技能调用与元数据)只在对应阶段使用。

### 开工前：想清楚做什么

| 我现在要做什么 | 调用 | 能帮我做什么 |
| --- | --- | --- |
| 从零构思产品 | [brainstorm](skills/brainstorm/SKILL.md) | 想几种产品形态，评估可行性、分析竞品、定 MVP、比较技术选型。也能只讨论其中一项。 |
| 有想法但说不清 | `reframe` | 找准概念，换个角度界定问题。 |
| 把想法再想深一点 | `sharpen` | 追问容易忽略的前提，改进任务描述。 |
| 理清思路、确定方向 | `pyramid-thinking` | 把决定拆成能用证据回答的问题。 |
| 看看别人怎么做 | `github-gem-seeker` | 找成熟的开源实现，判断能否复用。 |
| 探索不同方案 | `arena` | 让多个候选独立完成同一任务，再比较取舍。 |
| 找方案盲点 | `council` | 从不同视角找反例，检验关键假设。 |
| 快速验证想法 | `lora-mode` → [prototype](skills/lora-mode/playbooks/prototype.md) | 用一次性原型验证最不确定的环节。 |
| 制定开发计划 | `lora-mode` → [multi-phase-plan](skills/lora-mode/playbooks/multi-phase-plan.md) | 排依赖、分阶段，写清每一步怎么验收。 |

### 开发中：从设计到代码

| 我现在要做什么 | 调用 | 能帮我做什么 |
| --- | --- | --- |
| 设计系统架构 | `architecture-design` | 比较模块边界、数据归属和迁移代价。 |
| 设计 API | `architecture-design` | 定调用方需要的接口、签名和失败行为。 |
| 设计数据结构 | `engineering-principles` | 按读写方式选择结构，明确谁能改数据。 |
| 写类型和函数签名 | [engineering-principles](skills/engineering-principles/SKILL.md) | 让非法组合难以构造。通用原则适用于不同语言，TypeScript 另有[规则与示例](skills/engineering-principles/references/typescript.md)。 |
| 设计业务状态机 | `engineering-principles` | 列出允许的状态和转换，拒绝非法操作。 |
| 重构代码 | `engineering-principles` | 找出能删掉的复杂度，保留调用方依赖的行为。 |
| 设计产品操作流程 | `oil-ux` | 减少用户要做的决定，设计中断后的恢复路径。 |
| 设计界面 | `oil-ui` | 确定视觉方向、布局和信息层级。 |
| 写前端组件 | `oil-frontend` | 组织组件、状态和异步数据流。 |
| 做界面动效 | `oil-motion-effect` | 设计反馈和转场，检查卡顿和穿帮。 |
| 理解陌生代码 | `how` / `why` | `how` 追踪实际调用过程，`why` 查当初这样设计的原因。 |
| 系统学习一个技术 | `teach` | 结合例子和练习建立理解。 |
| 画架构图、流程图或时序图 | `archify` | 把模块和调用关系画出来。 |

### 验证、交付和查找技能

| 我现在要做什么 | 调用 | 能帮我做什么 |
| --- | --- | --- |
| 排查 bug | `debug` | 复现、定位根因，再按原步骤验证修复。 |
| 检查改动影响 | `blast-radius` | 追查改动之外可能受影响的调用方。 |
| 审查代码 | `code-review` / `review-loop` | 前者做一轮审查，后者多轮修复和复验。 |
| 确认功能真的可用 | `functional-verification` | 从真实入口走一遍用户任务。 |
| 写 PRD、ADR 或技术说明 | `technical-writing` / `engineering-writing` | 组织技术说明，写清需求、依据和取舍。 |
| 核对文档 | [doc-guard](skills/doc-guard/SKILL.md) | 对照原稿查数字、限制和例外，检查章节、格式与链接。 |
| 改文风 | `unslop` | 删套话和重复，保留原意和作者语气。 |
| 写 Issue | [issue-draft](skills/issue-draft/SKILL.md) | 用 `why` 说明影响，用 `how` 对照实际与期望行为，列出验收条件。 |
| 写 PR | [pr-open](skills/pr-open/SKILL.md) | 用 `why` 解释改动原因，用 `how` 对照改动前后，附验证、风险与恢复方式。 |
| 按阶段选择流程 | `lora-mode` | 从接手到验收，按当前任务选流程和[工程原则](skills/lora-mode/references/engineering-principles.md)。 |
| 忘了有哪些技能 | `lora-help` | 查入口和用法，不执行任务。 |

## 参与贡献

- [提 Issue](https://github.com/lora-sys/skills/issues/new)：附上调用的技能、脱敏后的提示词、实际结果和期望结果。
- [交 PR](https://github.com/lora-sys/skills/compare)：从 `main` 建分支，修改 `skills/<name>/` 下的源文件，附上能复现问题的用例和验证结果。提交规范见 [AGENTS.md](AGENTS.md)，第三方来源见 [NOTICE](NOTICE)。

<details>
<summary>提交前检查</summary>

```bash
python3 tools/skill_audit.py
python3 tools/check_skill_routes.py
python3 tools/check_host_policy.py
tools/run_doc_guard_ci.sh --skip-install
npx skills add . --list
```

</details>
