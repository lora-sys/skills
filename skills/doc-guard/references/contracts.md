---
doc_type: markdown
id: DOC-SKILLS-DOC-GUARD-REFERENCES-CONTRACTS-MD
owner: lora-sys
status: active
---

# 文档契约

## 分类维度

每份仓库文档同时具有四个属性：

- 场景：规划、实现、审查、运维、评估、交付。
- 类型：PRD、ADR、plan、规则、技能、评估用例、评估结果、普通说明。
- 格式：Markdown、JSON、CSV。
- 权威来源：用户指令、仓库规则、PRD、ADR、代码现状、格式规范。

类型决定内容责任，格式决定表示和校验。不能把 Markdown 的文风规则直接套到 JSON 字段或 CSV 列上。

## 首批类型

| 类型 | 内容要求 | 主要检查 |
|---|---|---|
| `markdown` | 结论或目的清楚，本地链接有效 | UTF-8、结尾换行、链接、prose lint |
| `prd` | Problem、Goals、Non-goals、Acceptance criteria | frontmatter、标题、prose lint |
| `adr` | Context、Decision、Consequences | frontmatter、标题、prose lint |
| `plan` | Goal、Scope、Steps、Verification | frontmatter、标题、prose lint |
| `rules` | 应写清作用域、触发、优先级、禁止事项 | prose lint；规则有效性由测试证明 |
| `skill` | frontmatter 的 name 和 description | 仓库 skill 审计、prose lint |
| `eval-cases` | 用例 ID、任务、预期事件、禁止事件、判定方式 | JSON Schema、自然语言字段 prose lint |
| `eval-results` | case、result、summary | CSV 结构、列约束、summary prose lint |

新文档可在 Markdown frontmatter 中声明 `doc_type`、`owner`、`status`。`status` 取 `draft`、`active`、`deprecated`、`archived`。未声明时按路径契约或格式基础契约检查。

## 权威顺序

冲突时按以下顺序裁决：

1. 用户当前明确指令。
2. 仓库规则，例如 `AGENTS.md`、`CLAUDE.md`。
3. 已批准的 PRD。
4. ADR 和已记录的设计决策。
5. 代码与可复现运行现状。
6. 格式规范。

格式规范只规定表示方式，不能推翻内容权威。代码与 PRD 冲突时，记录冲突并交给所有者裁决，不自动选一边。

## 目录规范

仓库根目录 `documentation-manifest.json` 是目录策略的权威来源。它声明默认允许的格式和类型，并为 `docs/`、`trace-evals/`、`skills/*/references/` 提供覆盖策略。检查脚本会拒绝目录策略不允许的格式或文档类型。

文档目录应有索引或 README，声明：

- 目录目的和允许的文档类型。
- 所有者和审查者。
- 权威来源与生成方式。
- 本地检查命令和 CI 检查命令。
- 生命周期与归档规则。

生成文档必须标记生成器和源文件。手改生成产物视为无效变更，除非同时修改生成器并重新生成。

## 跨文档 ID 图

PRD、ADR、plan 和评估用例必须有稳定 `id`。Markdown 使用 frontmatter `id`，JSON 使用顶层 `id`，CSV 使用 `id` 列。

引用可写在 frontmatter 或 JSON 的 `depends_on`、`references`、`supersedes`、`source_id`、`parent_id` 字段中，也可在 Markdown 正文使用 `[[ID]]`。检查脚本会报告重复 ID、未知引用和循环依赖。

## Schema 迁移

Schema 版本变化必须提供确定性迁移。首版支持：

```bash
python3 skills/doc-guard/scripts/migrate.py <files...> --contract eval-cases --write
```

该命令把评估用例从 schema version 1 升到 2，补充顶层 `id` 和每条用例的 `priority`。默认 dry-run，加 `--write` 才落盘。

## 旧文档分批迁移

```bash
python3 skills/doc-guard/scripts/legacy_report.py --output trace-evals/doc-guard-legacy.json
```

报告按目录分组，列出缺失元数据、稳定 ID 或旧 Schema 的文件。CI 只阻断变更文件；删除文档导致未变更文件出现悬空引用时，引用文件也会阻断。未变更文档按报告分批迁移，不要求一次性重写。

## 确定性事实门

有 source packet 时运行：

```bash
python3 skills/doc-guard/scripts/check.py <candidate.md> --source <source.md>
```

检查器比较数字、强制情态、否定、标识符和命名实体，并检查数字顺序。缺失、强化、反转或强否定新增即阻断；其他新增项为 warning。该门不证明语义连贯，也不证明所有关系保留；这些仍需语义审查和人工批准。

## 严重级

- `error`：阻断交付。
  - 无效编码或 JSON、CSV 解析失败。
  - Schema 违约或缺少必需章节。
  - 失效本地链接或强 AI 腔。
- `warning`：词汇、冗余、句式和建议级结构问题。必须逐条审查。
- `suggestion`：上游规则中的建议级提示，当前映射为 `warning`。

## 人工边界

Agent 可以检查格式、链接、Schema 和重复，也可以检查引用存在性与规则命中。人类必须批准：

- 产品目标、范围和非目标。
- 设计取舍、风险和验收阈值。
- 文档冲突的最终裁决。
- 规则豁免和例外。
- 对外发布内容。

## 迁移

旧文档不要求一次性重写。新增或实质修改的文档必须满足新契约；CI 首版只检查变更文件。批量迁移按目录和类型分批进行，每批保留检查结果和未决清单。
