# document-studio: 仓库文档生产与验收

> **适用**：新建、改写或实质编辑仓库文档。**主导 skill**：`skill:doc-studio`。

## 步骤

1. **分类与定源。** 确定场景、类型和格式，再确定读者任务、权威来源和所有者。冲突按 `skill:doc-guard` 的权威顺序处理。
2. **建 source packet。** 保留原始事实和不确定性，生成 fact ledger。生成文档先确认生成器。
3. **起草。** 按类型加载 `skill:technical-writing` 或 `skill:engineering-writing`；所有 prose 定稿前用 `skill:unslop`。
4. **语义审查。** 用 `skill:doc-studio` 的 rubric 生成 findings，不自动改稿。
5. **人工批准。** 文档所有者或用户应用、拒绝或调整 findings。产品目标、设计取舍、风险和例外必须由人批准。用户已明确给出具体语义改动、目标和边界时，可作为该项批准；笼统的“统一规范”不算，超出手写范围的 findings 仍须重新批准。
6. **确定性门禁。** 只运行 `skill:doc-guard` 的 `scripts/check.py --full`。有 source packet 时加 `--source`；文章追加 `--article-type <type>`。该入口统一输出文件行数、位置、命中原文、原因和建议。阻断项清零。
7. **盲评与回归。** 按类型抽样，隐藏来源评分。失败样本进入 `trace-evals/doc-quality/regression/`。
8. **交付。** 报告文件、source packet、findings、人工批准状态、门禁结果和盲评证据。

## 完成条件

- 文档类型、格式、所有者和状态明确。
- source packet 与 fact ledger 可追溯。
- 语义 findings 已由人处理。
- 事实门和 doc-guard 阻断项为零。
- 盲评满足 `skill:doc-studio` 的阈值，或明确标注未验证。
- 不把 lint 通过、路由命中或模型自评写成专业质量证明。
