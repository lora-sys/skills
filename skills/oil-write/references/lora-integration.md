---
doc_type: markdown
id: DOC-SKILLS-OIL-WRITE-REFERENCES-LORA-INTEGRATION-MD
owner: lora-sys
status: active
---

# Lora 集成契约

上游采访流程、底稿格式和大纲规则保持原样。本页只规定在 lora 仓库运行时的职责边界、路由、缺失依赖、门禁，以及逐轮确认与自主执行的关系。

## 职责边界

| 技能 | 负责 | 不负责 |
| --- | --- | --- |
| `skill:oil-write` | 从作者口述或零散笔记出发；逐字底稿、主心骨与大纲、参考说法和复述、成文改稿 | 仓库正式文档的结构契约、语义审查、确定性门禁 |
| `skill:pyramid-thinking` | 主心骨、MECE 分组、结论先行、叙事顺序和五问逻辑检查 | 代替作者原话、编造观点或自动批准文章 |
| `skill:doc-studio` | 仓库正式文档的 source packet、fact ledger、语义 findings 和人工批准 | 代替作者口述经历或观点；自动应用语义改写 |
| `skill:doc-guard` | 仓库文档的 manifest、Schema、链接、prose lint 和 `--source` 事实门 | 判断作者本人经历是否真实；替代人工批准 |
| `skill:technical-writing` | 技术文档的 Diátaxis 结构和技术句子标准 | 作者口述采访和底稿管理 |
| `skill:engineering-writing` | PR、Issue、审查意见和工程文档的证据式写法 | 个人观点文章的采访流程 |
| `skill:unslop` | 所有 prose 定稿前清除 AI 腔和套话 | 在 oil-write 流程里新增观点、感受或细节 |
| `skill:lora-mode` | 复述、任务路由、权限、验证和自主执行闭环 | 替作者回答采访问题或批准作者内容 |

## 路由选择

- 作者本人经历、判断、教程或长帖，素材零散并需要从零采访：走 `skill:oil-write`；进入主心骨、大纲和成文阶段前加载 `skill:pyramid-thinking`，用它检查结论、分组、顺序和逻辑跳跃。采访与作者原话仍由 oil-write 负责。
- 作者已经提供确认过的底稿，要求直接成文：同时加载 `skill:oil-write` 与 `skill:pyramid-thinking`。oil-write 负责逐字底稿、参考说法、作者复述和成文改稿；pyramid-thinking 负责一句话主心骨、MECE 分组、叙事顺序和五问检查。不得跳过作者确认而把参考说法当成作者原话，也不得重新采访；缺作者原话时用 `[待作者补充：……]` 标记后继续交付正文。已确认事实足以直接支撑主心骨时，直接提炼并成文，不把整篇主观点确认设为交付前置；只有缺失具体原话处使用标记，不在文末追加整篇待确认。
- 已有成稿，只做句子润色：直接走 `skill:unslop`，不启动采访流程。
- 仓库 PRD、ADR、plan、规则、技术说明、报告、PR 正文、Issue 或审查意见：走 `skill:lora-mode` 的仓库文档流程：加载 `skill:doc-studio`、`skill:doc-guard`；技术文体加载 `skill:technical-writing` 或 `skill:engineering-writing`。
- 作者先采访、成稿后要进入仓库正式文档：先按 `skill:oil-write` 完成作者确认，再按 `skill:lora-mode` 的仓库文档流程建 source packet 和 fact ledger。底稿作为一手来源保留，正文结构和门禁按仓库文档契约执行；与作者原话冲突时停下交作者决定。

## 缺失依赖与素材

### 没有 oil-tone

本仓库不安装 `oil-tone`。第 4 步润色先执行上游“只改句子，不改标题、顺序、例子和事实”的标准，需要加载 `skill:unslop` 时只使用受限模式：

- 只清理口头重复、错别字和语病；合并多轮复述里重复出现的同一事实或说法，只保留一处。
- 保留作者的说法与顺序，不改标题、例子、数字和观点。
- 跳过 `unslop` 的 `Adding soul`：不新增观点、感受、复杂化表达、细节或故意保留的凌乱。
- `unslop` 的句式规则与作者原话冲突时保留作者原话，标给作者决定；不得为了消除模板句式改动作者结论。
- 润色后逐条核对正文的观点、例子和数字仍能在底稿找到来源轮次。

### 缺少作者原话

- 作者没有要求直接成文，且开篇、结尾或核心节缺原话时先补问 1 轮，每轮 1–2 个问题；不替作者编经历、数字、例子或读者痛点。
- 作者已经提供确认底稿并明确要求直接成文时，不重新采访；缺失处写 `[待作者补充：……]`，继续交付正文并保持未确认状态。交付说明必须逐条复述底稿事实及方向，正文与交付说明都不得改写数字或因果。
- 作者明确要求先看草稿时，缺失处写 `[待作者补充：……]`，不把缺口语成成稿。
- 没有作者原始输入时停在采访步骤，不直接生成文章。

## 落盘与门禁

- 底稿、大纲和正文默认与正文放在同一目录；项目指定目录时按项目目录。
- 文章不进入仓库文档体系时，使用受限 `skill:unslop` 自检并交付底稿、大纲、参考说法清单和正文，不强制 `skill:doc-studio` 或 `skill:doc-guard` prose lint。
- 文章或改写结果写入 `docs/`、`trace-evals/`、`skills/*/references/` 等受 `documentation-manifest.json` 管理的路径时，按仓库文档契约执行：走 `skill:doc-guard`，有 source packet 时加 `--source`，Markdown 再运行 `skill:doc-studio` 的 `scripts/audit.py --strict`。需要 `check:articles` 时按其支持的 `doc_type` 分类；个人文章不伪装成 `report` 或 `prd`。
- 作者原话与仓库 lint 冲突时停在人工决定：保留事实记录，由作者决定改写还是调整文档类型，不静默改写作者观点来通过 lint。

## 逐轮确认与自主执行

`oil-write` 的采访回答、大纲确认和作者复述是内容输入门，不属于“是否继续推进”的工程询问。`lora-mode` 的自主执行模式可以推进采访问题、底稿整理、大纲草稿和参考说法清单，但不得替作者回答、编造观点或自动批准作者步骤。缺少作者输入时停在当前步骤，留下已完成的底稿或大纲和待补问题清单，并说明下一步需要作者提供的原话。只有作者明确要求跳过确认先看草稿时，才使用 `[待作者补充：……]` 继续，并保持未确认状态。
