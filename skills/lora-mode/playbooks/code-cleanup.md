# code-cleanup: 代码库清理与 AI slop 审计

> **适用**：用户明确要求清理 AI slop、死代码、无用抽象、过期文档或注释，或明确要求全仓审计。PR 的局部清理按 `references/dead-code-prevention.md` 与 `playbooks/pr-open.md` 执行，不调用本 playbook 的全仓审计。

## 判定范围

- PR 局部清理是默认路径：触发条件、完成定义、候选证据和删除后复验统一按 `references/dead-code-prevention.md` 规则 1–6 执行；不能等到项目结束或单独的清理任务。
- 只有用户明确要求整理整个代码库或指定全仓范围时，才执行下方全仓审计并输出候选清单，仅处理已获授权的低风险项。全仓审计不替代每个 PR 的局部清理。
- 用户只指定文件或功能时，仅审查指定范围及其直接调用方。
- 按意图、调用方、动态加载、公开契约、共享状态和持久数据判断影响面。任务意图选流程；复杂度、风险和验证难度只调整深度，不用 S/M/L 或文件数阈值分级。涉及结构重构时，先用当前真实入口和代表输入记录行为契约，再迁移调用者，用同一入口与输入对照输出、状态和失败路径。

## 文档循环（唯一权威正文）

以下英文为用户指定原文，逐字保留。其他技能、hooks 和 harness adapter 只引用本节，不复制、不翻译、不另建模板。

```text
Audit all unstructured agent-facing text in this repo (AGENTS.md, skills, cursor rules, architecture/spec markdown docs) and replace as much of it as possible with executable code, types, lints, and tests. Then prove empirically what text actually earns its context window.

1. Inventory: list every doc, rule, and skill file, its byte size, and classify each claim into:
   - Restates code or types (delete)
   - Mechanically enforceable (convert into a linter, compiler check, typed API, or test, then delete the prose)
   - Irreducible judgment call (candidate to keep, only if concise)

2. Prune and enforce: move enforceable rules into CI/lints/tests first, delete the dead prose, and shrink root instructions to only what automated checks cannot catch.

3. Run a blinded ablation eval before keeping any remaining instructions/skills:
   - Pick 1 to 2 representative real tasks from this repo with an objective rubric and stress tests.
   - Pre-register a prune rule before running (for example: drop the larger text set unless its median beats the smaller set by at least 2 points).
   - Run 3 fresh isolated replicates per condition on clean commits that differ ONLY in the text under test:
     - A: full current instructions/skills
     - B: domain-only instructions
     - C: minimal root instructions only (0 skills/extra docs)
   - Audit transcripts for leaks (verify which files were actually opened vs just sitting in the system prompt).
   - Grade blinded diffs + built artifacts only (strip branch names, SHAs, and notes) using a separate judge model + automated probe tests.

4. Report the scorecard, which docs/skills were never opened, where extra text hurt or helped, and delete everything that fails the pre-registered prune rule. Turn any recurring failure modes into tests or lints, not new prose.
```

## 全仓审计（明确要求全仓，或变更涉及全仓调用者）

1. **确认起点。** 检查仓库结构、工作区状态、默认分支、构建配置、测试命令、CI、应用入口和架构规则。保护未提交的用户改动；代码修改必须使用独立任务分支。记录 base 与 head SHA，避免将既有改动计入本次清理。
2. **记录基线。** 从既有配置中识别 lint、类型检查、测试和构建命令。运行适用的仓库门禁，逐项记录执行命令、实际输出与既有失败项。未经用户明确授权，不得为分析工具安装新依赖。
3. **收集候选。** 优先使用项目已有的死代码分析、依赖检查或代码复杂度工具。缺乏现成工具时，结合语言服务器、编译器报错、测试覆盖与全局搜索。静态分析结果仅作为候选，不单独构成删除证据；候选证据按 `references/dead-code-prevention.md` 规则 2 记录，可用 `tools/dead-code-candidates.schema.json` 与 `tools/dead_code_candidates.py` 校验格式。
4. **核实可达性。** 检索跨模块调用、字符串引用、动态导入、文件系统路由、插件注册表、脚本入口、公开 API、代码生成和运行时配置。完整追踪候选代码的调用方与消费方。
5. **检查设计与错误路径。** 审查重复辅助函数、纯转发包装、过度抽象、无效防御分支、静默吞错和冗余实现。保留记录业务原因、安全边界或隐式不变量的关键代码。
6. **审计文档与注释。** 文档生命周期、enforcement-first 剪枝与盲测消融按本节英文正文执行；本步骤只补充操作顺序。对照当前代码、配置及 CI 核实 README、AGENTS.md、docs 及其他 Markdown 文件。将文档明确标注为有效、过时、已替代或历史归档。删除复述代码逻辑的注释、已注释代码块和过期调试输出；保留业务背景、约束、许可证与工具指令。注释清理遵循 `references/comment-review.md`；文档改写遵循 `skill:engineering-writing` 与 `skill:unslop`。
7. **先列清单。** 逐项记录文件路径、代码位置、拟删除内容、删除理由、引用证据、风险等级和验证方式。单独标出涉及动态加载、公开 API、数据库迁移、生成代码、运行配置或兼容路径的边界项。仅自动处理高置信度、低风险的代码行、注释或局部实现。
8. **分批修改与复验。** 每批次仅处理一类核心问题。每批修改后立即运行覆盖受影响行为的检查，并与基线严格比对。新增失败必须先定位修复；既有失败如实保留记录。检查 diff，确保不引入无关重构或格式化噪声。
9. **汇总证据。** 完整报告已删除的文件、代码行、依赖、文档和注释；附带 lint、类型检查、测试和构建结果；列出未解决风险。可提出针对本次发现的 CI 规则建议，但未经授权不得擅自新增 CI 配置。

## 删除边界

- 不得仅凭未引用报告直接删除文件、依赖、插件、公开接口、数据库迁移、兼容路径或动态加载模块。
- 删除版本受控文件或分支前，必须先提供精确清单、关联证据与风险说明，暂停等待用户显式确认。用户笼统要求「清理」不构成删除授权。
- 证据不足的候选仅列入待确认清单。不得使用大范围 ignore 规则掩盖分析结果，亦不得在缺乏针对性验证时声称行为不变。
- 文档权威、生成文档与历史文档归属按 `references/document-authority.md`；临时代码元数据按 `references/dead-code-prevention.md` 规则 6，不由本 playbook 另定格式。
