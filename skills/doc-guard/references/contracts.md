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

## Frontmatter 边界

frontmatter 必须位于文件开头，由 `---` 包围，采用检查器支持的扁平键值、键下列表、`metadata` 缩进映射或块标量形式。块最多 60 行、64 个顶层键；未知键、重复键、超限块或无法识别的行都不视为 frontmatter，整块留在正文中参与 prose lint。

支持的键分为三组：

- 技能元数据：`name`、`description`、`license`、`compatibility`、`metadata`、`allowed-tools`、`disable-model-invocation`、`references`、`paths`。
- 文档元数据：`doc_type`、`id`、`owner`、`status`。
- 显示元数据：`title`、`date`、`tags`、`author`。
- 作者与发布元数据：`authors`、`aliases`、`slug`、`draft`。
- 文档引用：`depends_on`、`references`、`supersedes`、`source_id`、`parent_id`。

合法 frontmatter 在 lint 前按原行数屏蔽，因此报告行号与列号对应原文件，不因剥离头部而偏移。该边界防止设计 Token、YAML 配置或长正文被误判为元数据。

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

## 项目术语

仓库根目录 `.doc-guard.json` 可声明项目词汇白名单：

```json
{"allowed_terms": ["Harness"]}
```

`allowed_terms` 必须是非空字符串数组。匹配区分大小写并要求完整命中，只抑制 vocabulary 类规则；结构、事实、助手腔和人工批准门不受影响。命令行 `--allow-term` 与项目配置叠加，适合一次性验证。产品名与普通同名词分别列出，避免把通用词一起豁免。

## 统一命令行输出

定稿检查只使用 `scripts/check.py --full`。文本输出按文件分组，包含总行数和汇总计数。每条问题包含位置与源行；命中原文、原因和建议按工具可用性填充。JSON 输出在 `summary.files` 与 `findings` 中给同样的结构化字段。prose finding 还记录 `profile` 与 `rules_version`，便于复现规则版本。`location` 主要给 JSON 或 CSV 字段路径，Markdown 使用 `line`, `column`, `range_unit`, `source_line`。prose 规则的 `range_unit` 为 `unicode-scalar`，列号按 Unicode 码点计算，避免 emoji 改变编辑器位置。`--strict` 把必需工具跳过或失败视为阻断，`--article-type` 把文章结构检查并入同一入口。底层 `doc-studio` 适配脚本不是独立交付命令。

## 场景 profile

`assets/ai-style/profiles.json` 是场景规则的唯一配置源。profile 选择引擎 purpose，并可调整规则严重级或停用不适合该场景的规则。词汇表规则默认建议级，不作为阻断项。技术、PR、规则、提交和代码注释场景会停用公文套话；规则场景允许规范句的平行结构；提交和代码注释场景停用只适用于长文的节奏规则。profile 不得停用事实、代码保护或人工批准门。

规则包与 `doc-studio/assets/banned-expressions.json` 必须由 `tools/sync_ai_style_catalog.py` 同步。`trace-evals/ai-tone/corpus.json` 与 `tools/ai_tone_benchmark.py` 守 seeded recall、clean-control pass rate、false-positive rate 和关键内容保留。分数是写作质量指标，不是 AI 作者身份概率。

## 跨文档标识图

PRD、ADR、plan 和评估用例必须有稳定 `id`。Markdown 使用 frontmatter `id`，JSON 使用顶层 `id`，CSV 使用 `id` 列。

引用可写在 frontmatter 或 JSON 的 `depends_on`, `references`, `supersedes`, `source_id`, `parent_id` 字段中，也可在 Markdown 正文使用 `[[ID]]`。检查脚本会报告重复 ID、未知引用和循环依赖。

## Schema 迁移

Schema 版本变化必须提供确定性迁移。首版支持。以下 `<doc-guard-dir>` 指宿主加载本技能时给出的绝对目录：

```bash
python3 "<doc-guard-dir>/scripts/migrate.py" <files...> --contract eval-cases --write
```

该命令把评估用例从 schema version 1 升到 2，补充顶层 `id` 和每条用例的 `priority`。默认 dry-run，加 `--write` 才落盘。

## 旧文档分批迁移

```bash
python3 "<doc-guard-dir>/scripts/legacy_report.py" --output trace-evals/doc-guard-legacy.json
```

报告按目录分组，列出缺失元数据、稳定 ID 或旧 Schema 的文件。CI 只阻断变更文件；删除文档导致未变更文件出现悬空引用时，引用文件也会阻断。未变更文档按报告分批迁移，不要求一次性重写。

## 确定性事实门

有 source packet 时运行：

```bash
python3 "<doc-guard-dir>/scripts/check.py" --full <candidate.md> --source <source.md>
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
