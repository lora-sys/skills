---
name: doc-guard
description: 仓库文档定稿前强制检查 Markdown、JSON、CSV、规则文件、PRD、plan 和 PR 正文。校验目录 manifest、结构、Schema、稳定 ID、跨文档引用图、本地链接和 AI 腔；用于创建或修改任何仓库文档，不用于纯代码改动，也不替代事实审查或人工批准。
---

# Doc Guard

仓库文档写入后，定稿前必须运行本技能的检查脚本。检查覆盖格式契约和自然语言质量，不以“读起来还行”跳过。

## 流程

1. 确定文档类型、格式、读者、权威来源和所有者。类型与格式分开判断，例如 PRD 是类型，Markdown 是格式。
2. 读取 `references/contracts.md` 和 `references/contracts.json`。没有契约时使用对应格式的基础检查，并在交付中注明缺口。
3. 使用现有写作技能完成草稿。技术文档用 `skill:technical-writing`，PR、Issue 和工程文档用 `skill:engineering-writing`，所有 prose 定稿前用 `skill:unslop`。
4. 将 `<doc-guard-dir>` 替换为宿主加载本技能时给出的绝对目录，不要从当前仓库根目录推断路径。首次使用安装 Schema 校验依赖，并对本次改动文件运行：

   ```bash
   python3 -m pip install -r "<doc-guard-dir>/requirements.txt"
   python3 "<doc-guard-dir>/scripts/check.py" --full --profile <profile> <changed-docs...>
   ```

   行内文本使用同一入口：`python3 "<doc-guard-dir>/scripts/check.py" --text "<draft>" --profile <profile>`。可用 profile 为 `technical`, `pr`, `chat`, `article`, `email`, `academic`, `social`, `rules`, `commit`, `code-comment`, `translation`。有 source packet 时追加 `--source <source.md>`，检查数字、情态和否定是否丢失。文章结构、本地图片和 alt text 使用同一入口：对单篇文章追加 `--article-type <prd|adr|plan|report|rules>`。`--full` 接入 markdownlint、Vale、lychee、check-jsonschema 和 Frictionless；CI 再加 `--strict`，必需工具被跳过或失败时阻断。需要机器可读结果时加 `--format json`；CI 注解使用 `--format github`。只检查格式时加 `--no-prose`，但不能把该选项用于最终交付。
5. 项目术语放入仓库根目录 `.doc-guard.json`：

   ```json
   {"allowed_terms": ["Harness"]}
   ```

   `allowed_terms` 是非空字符串数组，按完整匹配、区分大小写，只抑制 vocabulary 类规则；不会抑制结构、事实或人工批准门。一次性豁免用 `--allow-term Harness`，与项目配置叠加。产品名与普通同名词需要分别列出。
6. 修复全部 `error`。逐条审查 `warning`；保留时必须说明理由，不能静默忽略。Schema、链接和编码错误必须修复，不能靠改写措辞掩盖。旧 Schema 使用 `scripts/migrate.py`，旧文档 backlog 使用 `scripts/legacy_report.py`。
7. 将检查命令、退出码和未决项写入交付证据。文件再次变化后重新运行。

## 输出契约

默认文本输出按文件分组，先给总行数、finding 数和失败数。每条问题给出行号、列号、规则和严重级。内容字段包含命中原文、源行、原因和建议；工具没有对应信息时留空。无问题的文件也列出行数。`--format json` 在 `summary.files` 中给每个文件的行数与计数，在 `findings` 中给 `line`, `column`, `range_unit`, `location`, `evidence`, `source_line`, `reason`, `suggestion`, `file_lines`, `profile`, `rules_version`。退出码由 `--fail-on` 控制，默认有 `error` 即非零。

## 强制规则

- 不自动改写事实、需求、决策和不确定性。AI 腔修复只改变表达，不改变含义。
- Markdown 代码块、行内代码、frontmatter 和链接地址不参与 prose lint。frontmatter 只接受文件开头、有闭合分隔线、最多 60 行和 64 个顶层键且键名受支持的元数据块；未知、超限或格式不符的块保留为正文。frontmatter 按原行数屏蔽，报告行号始终对应原文件。JSON 与 CSV 只检查契约声明的自然语言字段。
- 目录策略读取仓库根目录 `documentation-manifest.json`。稳定 ID、未知引用、重复 ID 和循环依赖属于阻断项。
- `--source` 启用确定性事实门：缺失、强化、反转或强否定新增直接阻断；其他新增项为 warning。事实门不判断语义连贯，也不替代人工批准。
- `strong` 规则映射为 `error`，建议级规则映射为 `warning`。默认 `error` 阻断交付。场景 profile 可调整严重级或停用不适合该场景的规则，但不得关闭事实、代码保护或人工批准门。
- 规则包、场景 profile 或 copy catalog 变化后，运行 `python3 tools/sync_ai_style_catalog.py --check`、`python3 tools/generate_ai_tone_corpora.py --check --output-dir trace-evals/ai-tone/synthetic`、开发集与 holdout 基准、curated 基准和 adversarial 基准。基准测试违例必须修复规则或语料，不得放宽阈值。
- 技术文档模式下，按源行判断的列表和表格行不触发中文相邻句同款与顿号过密规则；密集破折号每个文本块只报告一次。词汇、助手腔和正文段落规则保持启用。
- 上游规则来自 `assets/ai-style/en.json` 和 `assets/ai-style/zh.json`，新增规则只写入 `local-en.json` 或 `local-zh.json`；场景配置在 `profiles.json`。引擎来自 `vendor/naturable-rules@1.2.0/`。来源和许可见 `references/upstream.md`。
- 缺少 Node.js 或 `jsonschema` 时按 `requirements.txt` 和技能说明补齐，不绕过检查。
- 本技能不批准需求、不裁决文档冲突、不替代独立审查。需要人类判断的事项交给所有者或用户。

## 适用边界

- 适用格式：Markdown、JSON、CSV。
- 适用类型：规则文件、PRD、ADR、plan、评估数据、报告、PR 正文。
- 不适用：纯代码改动且没有文档变化；第三方 vendor 内容；生成文件的中间产物。
- 生成文档必须同时检查生成器和生成结果，不能只改产物。
