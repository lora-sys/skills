---
doc_type: markdown
id: DOC-SKILLS-DOC-GUARD-REFERENCES-CONTRACTS-MD
owner: lora-sys
status: active
---

# 文档契约

## 分类维度

每份仓库文档同时具有四个属性：

- 场景：规划、实现、审查、运维、交付。
- 类型：PRD、ADR、plan、规则、技能、普通说明。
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
| `rules` | 应写清作用域、触发、优先级、禁止事项 | 指定 `--article-type rules` 后检查 Scope、Rule、Exceptions、Enforcement |
| `report` | Result、Method、Evidence、Limitations | 结果章节靠后时提示检查结论位置 |
| `skill` | frontmatter 的 name 和 description | 仓库 skill 审计、prose lint |
| `json` | 数据可解析 | 语法、目录清单的 Schema |
| `csv` | 表头完整，列数一致 | 引号、重复列、行宽 |

新文档可在 Markdown frontmatter 中声明 `doc_type`、`owner`、`status`。`status` 取 `draft`、`active`、`deprecated`、`archived`。未声明时按路径契约或格式基础契约检查。

## Frontmatter 边界

frontmatter 必须位于文件开头，由 `---` 包围，采用检查器支持的扁平键值、键下列表、`metadata` 缩进映射或块标量形式。块最多 60 行、64 个顶层键；未知键、重复键、超限块或无法识别的行都不视为 frontmatter，整块留在正文中参与 prose lint。

支持以下键：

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

仓库根目录 `documentation-manifest.json` 声明允许的格式和文档类型。检查脚本按文件所在目录应用相应限制。

项目已有生成文档时，按现有命令从源文件重新生成，不手改产物。

## 项目术语

仓库根目录 `.doc-guard.json` 可声明项目词汇白名单：

```json
{"allowed_terms": ["Harness"]}
```

`allowed_terms` 必须是非空字符串数组。匹配区分大小写并要求完整命中，只抑制 vocabulary 类规则；结构、事实、助手腔和人工批准门不受影响。命令行 `--allow-term` 与项目配置叠加，适合一次性验证。产品名与普通同名词分别列出，避免把通用词一起豁免。

## 统一命令行输出

定稿运行 `scripts/check.py --full`。文本输出按文件分组，列出总行数、问题数和失败数。`--format json` 在 `summary.files` 与 `findings` 中给出相同信息。有行列信息时用 `line`、`column` 定位，Markdown 另附 `source_line`。文风检查记录 `profile` 与 `rules_version`，列号按 Unicode 码点计算。`--strict` 在必需工具跳过或失败时阻断。

`--article-type` 对一份 Markdown 检查章节和图片。中英文标题见 [contracts.json](contracts.json)，例如“目标”和“非目标”是两个独立章节。代码示例里的标题和图片不参与检查。原稿优先用 `--source` 指定，否则依次在项目的 `sources/<相对路径>`、`sources/<文件名>` 和文章旁的 `sources/<文件名>` 查找。找不到时报告 `source.missing`。没有原稿的新文档按所属目录或 `doc_type` 检查。

## 场景 profile

`assets/ai-style/profiles.json` 是场景规则的唯一配置源。场景决定检查用途和停用的规则。词汇提示在命令行显示为 `warning`，默认不阻断。技术、PR、规则、提交和代码注释场景会停用公文套话；规则场景允许规范句的平行结构；提交和代码注释场景停用只适用于长文的节奏规则。profile 不得停用事实、代码保护或人工批准门。

文风检查直接读取 `assets/ai-style/` 下的规则包。检查结果不能用于判断作者身份。

## 跨文档标识图

PRD、ADR 和 plan 必须有稳定 `id`。Markdown 使用 frontmatter `id`，JSON 使用顶层 `id`，CSV 使用 `id` 列。

引用可写在 frontmatter 或 JSON 的 `depends_on`, `references`, `supersedes`, `source_id`, `parent_id` 字段中，也可在 Markdown 正文使用 `[[ID]]`。检查脚本会报告重复 ID、未知引用和循环依赖。

## 确定性事实门

有原稿时运行以下命令。`<doc-guard-dir>` 指宿主加载本技能的绝对目录。

```bash
python3 "<doc-guard-dir>/scripts/check.py" --full <candidate.md> --source <source.md>
```

检查器比较数字、常用单位、义务与否定词、标识符和部分英文专名。丢失原值、加强义务或新增强否定会阻断交付。两稿共有的数值按首次出现的顺序比较，顺序变化也会阻断交付。新增数字和专名会提示复核。

即使退出码为 0，也要核对主体、权限、数值归属、条件和例外。`check.py` 的 JSON 输出中，`summary.manual_review` 提醒读者复核，不计入告警。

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

## 检查范围

CI 检查变更文档。删除或移动文档后，其他文件中指向旧路径的失效引用也会阻断检查。
