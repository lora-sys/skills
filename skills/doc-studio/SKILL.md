---
name: doc-studio
description: 仓库文档起草、改写和语义审查的工作台。用于 PRD、ADR、plan、技术说明、规则、报告和 PR 正文；先建 source packet 与 fact ledger，再生成语义 findings，人工批准后运行 doc-guard、成熟工具审计与盲评。不用于纯代码改动，不自动批准语义改写。
---

# Doc Studio

文档质量由人类判断和确定性门禁共同保证。实验表明自动语义改写会丢事实，因此本技能不自动应用语义编辑。

## 流程

1. **分类。** 确定场景、文档类型、格式、读者任务、权威来源和所有者。
2. **建 source packet。** 保留原始事实、数字、标识符、否定、情态、例外和不确定性。生成 fact ledger。
3. **起草。** 技术文档用 `skill:technical-writing`，PR 和工程文档用 `skill:engineering-writing`。需要机制或理由时用 `skill:how`、`skill:why`。
4. **语义审查。** 按 `references/rubric.md` 和 `references/calibration.md` 生成 findings，不直接改稿。按 `references/review-lenses.md` 选择成熟方法，按 `references/standards-map.md` 追溯公开标准。每条 finding 必须引用 draft span、source fact 和最小修改建议。
5. **人工编辑。** 由文档所有者或用户应用、拒绝或调整 findings。产品目标、设计取舍、风险和例外必须由人批准。
6. **确定性门禁。** 运行 `skill:doc-guard`；有 source packet 时加 `--source`。Markdown、JSON、CSV 再运行 `scripts/audit.py --strict`，接入 markdownlint、Vale、lychee、check-jsonschema 和 Frictionless。每篇 prose 定稿后必须运行 `npm --prefix skills/doc-studio run lint:copy -- <files>`；有原稿的文章还必须运行 `npm --prefix skills/doc-studio run check:articles -- <article> --source <source> --type <type>`。阻断项清零后才能交付。
7. **盲评。** 按文档类型抽取样本，隐藏来源评分。路由命中、lint 通过和模型自评都不能替代盲评。
8. **沉淀。** 有效规则进入 lint 或测试；高误报规则删除或降级；新失败进入回归语料。

## 强制规则

- 不自动应用语义 findings。
- 不把人类原始资料直接称为专业金标准；金标准需要人工编辑和盲评确认。
- 不为了结构分删除事实、例外或不确定性。
- 不声称达到专业人工水平，除非盲评和支持证据满足阈值。
- 每次修改后重新运行事实门和 doc-guard。
