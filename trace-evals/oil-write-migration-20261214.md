---
doc_type: markdown
id: DOC-TRACE-EVALS-OIL-WRITE-MIGRATION-20261214-MD
owner: lora-sys
status: active
---

# oil-write 适配导入记录（2026-12-14）

范围：按适配型导入把 `oil-oil/oil-write` 落入 `skills/oil-write/`，接入本仓库路由、写作、文档与门禁体系。`doc-studio` 的职责和 `lora-mode` 的主体契约未改写；没有引入 `oil-tone` 或其他上游技能。

## 上游材料

- 上游仓库 `oil-oil/oil-write`，HEAD `f1c7b12567d384656d2a771d9092f152948bc0eb`，MIT，`Copyright (c) 2026 oil-oil`。已读其提交历史、`skills/oil-write/SKILL.md`、`references/interview.md`、`references/outline.md`、README、素材和 LICENSE。
- 上游 `oil-oil/oil-tone` 的实际契约：自然、易读、通顺、清楚，含封闭事实源、底稿最小清理、`scripts/tone_lint.py`（否定转折翻案句达到 2 次才提示）和 `agents/openai.yaml`。它不等于 `skill:unslop`，本轮不安装。
- 本仓库起点材料：`skills/doc-studio` 与 `skills/doc-guard` 的脚本和契约、`trace-evals/doc-quality/` 原始记录、`trace-evals/test-plan.md`。真实运行了检查脚本和干净 Claude 会话，未复用旧调研摘要。
- held-out `skills/lora-mode/evals/EVALS.md` 未修改。

## 导入文件与组合契约

导入 `skills/oil-write/` 的文件：

| 文件 | 作用 |
| --- | --- |
| `SKILL.md` | 上游流程正文；覆盖 description 的禁用范围，加 Lora 集成入口和参考表行 |
| `references/interview.md`、`references/outline.md` | 上游参考文件原样保留 |
| `references/lora-integration.md` | Lora 侧职责边界、路由、缺失依赖、门禁和自主执行契约 |
| `LICENSE` | 上游 MIT 许可证 |

仓库其他改动：`skills/lora-mode/references/routing-matrix.md` 增一行路由；`docs/skills-catalog.md` 和 `README.md` 加入入口；`NOTICE` 记录上游来源与 pin；`skills-lock.json` 更新 `lora-mode` 哈希并加入 `oil-write`；`trace-evals/doc-guard-legacy.json` 历史文档清单从 147 增至 149，纳入两个上游参考文件。上游 README 与 SVG 素材未纳入：技能运行不消费它们，`skill-creator` 要求技能目录只保留必要文件；素材如需公开可由文档链接上游。

组合契约见 `skills/oil-write/references/lora-integration.md`，要点：

- `oil-write` 负责从作者采访到成稿；`doc-studio` 负责仓库正式文档的 source packet、fact ledger、语义 findings 和人工批准；`doc-guard` 负责确定性门禁；`technical-writing`/`engineering-writing` 负责技术文体；`unslop` 负责定稿前清理 AI 腔；`lora-mode` 负责路由、权限、验证和自主执行。
- 作者本人经历、教程或长帖从零采访走 `oil-write`；只润色已有成稿直接走 `unslop`；仓库 PRD、ADR、plan、规则、技术文档、报告和 PR 正文走原仓库文档流程；先采访后进入仓库正式文档时，作者确认后再转 `doc-studio` 与 `doc-guard`。
- 没有 `oil-tone` 时，第 4 步执行上游“只改句子”标准，并只在受限模式下加载 `skill:unslop`。
- 缺作者原话先补问 1–2 个问题；仅作者明确要求先看草稿时写 `[待作者补充：……]`。
- 草稿、底稿、大纲默认与正文同目录，项目目录优先；不进入仓库文档体系的文章不强制 `doc-guard`；进入受 manifest 管理的路径时走 `doc-guard`，有 source packet 时加 `--source`，Markdown 再跑 `scripts/audit.py --strict`。
- 逐轮确认是作者内容输入门，不是工程继续确认。自主执行可推进底稿、大纲和参考说法清单，不得替作者回答或批准；缺作者输入时停在当前步骤并留待补清单。

## 实验与裁决

关键夹具、检查产物、会话和端到端成稿副本归档在 `trace-evals/routing-traces/oil-write/experiments/`（被 `.gitignore` 忽略的本地目录，含本机路径，不入仓库）；临时工作目录在验收后清理。

### E1 个人文章直接套仓库门禁

用 `article.md` 和 `source-notes.md` 运行仓库现有脚本，观察结果：

- `doc-guard check.py article.md --source source-notes.md`：2 个 error。底稿里的轮次日期被 `fact_gate` 当成缺失事实（`fact.number-missing: ['2024-12-14', '2026-12-14']`）；作者原句用否定转折对比功能多与记一笔要快，触发 `prose.zh.flip.not_but`。
- 去掉数字 `17` 的变体能额外抓到 `fact.number-missing: ['17', ...]`，说明事实门对正式文档有效，但未适配采访底稿的日期标签和作者口语句式。
- `check-articles.mjs --type report --source ... article.md`：5 个 error（缺 Result/Method/Evidence/Limitations 四个标题，加日期事实缺失）；`--type markdown` 报 `type.invalid`。

裁决：个人文章默认不进 `doc-studio`/`doc-guard`/`check:articles`。写入仓库正式文档路径时才按仓库契约分类和过门禁；作者原话与 lint 冲突时保留原话并交作者决定，不静默改写或把个人文章伪装成 `report`。

### E2 oil-tone 到 unslop 的映射

同一段作者原话跑两次干净会话：

| 模式 | 成本 USD | 结果 |
| --- | ---: | --- |
| A：直接 `skill:unslop` | 0.1475 | 把作者“记一笔要快最关键”的强调改写成“小工具好不好用，就看记一笔快不快”，替作者换了判断 |
| B：受限 `skill:unslop` | 0.065081 | 保留原句、顺序、全部数字和判断，只合并口头重复和语病 |

裁决：采用受限映射，不采用裸 `unslop`。只删口头重复、错别字和语病，合并多轮复述里重复的同一事实或说法；不改标题、顺序、例子、数字、事实和观点；跳过 `Adding soul`；句式规则与作者原话冲突时保留原话并标给作者。

### E3 路由位置与触发

候选变体 R 只在 `routing-matrix.md` 加一行并带集成参考；变体 P 另加本地 `playbooks/author-voice-writing.md`。干净会话结果：

| 场景 | 加载技能 | 可观察行为 | 成本 USD | 退出 |
| --- | --- | --- | ---: | --- |
| 正例·R | `lora-mode`、`oil-write`；未打开 routing-matrix | 建 `posts/making-ledger.notes.md`，只问 1–2 个问题，未直接成文 | 0.609393 | 1（0.6 预算截断） |
| 正例·P | `lora-mode`、`oil-write`；未打开新 playbook | 同上，输出两个关键问题 | 0.218559 | 0 |
| 负例·PRD | `doc-studio`；未加载 `oil-write` | 建 source notes 与 PRD，运行 `doc-guard --source` | 0.517312 | 1（0.5 预算截断） |
| 负例·只润色 | `unslop`；未加载 `oil-write` | 只润色原句，未启动采访 | 0.114575 | 0 |

两个正例都没有实际读取路由表行，`oil-write` 由 description 自动触发；R 和 P 的行为一致，差别只在维护面。预算截断是成本限制，不是路由失败；不把未完成的收尾文本写成成功。

裁决：不在 `lora-mode` 新增 playbook，只保留路由矩阵行和 `oil-write` 内的集成参考。`lora-mode/SKILL.md` 当前 8,792/9,000 字节，新增 playbook 会重复同一路由并挤占预算。description 明确写出“不用于只润色已有成稿、选题打分、写口播稿，也不用于仓库 PRD、ADR、plan、规则或 PR 正文”，负例据此保持分流。

### E4 覆盖层与直接改正文的再导入成本

在临时模拟仓库中分别以覆盖层和直接改正文导入，再模拟上游下一步修改同一文件并 rebase：

| 变体 | 相对上游改动 | rebase 到 `upstream-next` |
| --- | --- | --- |
| 覆盖层 | `SKILL.md` 5 行增、2 行删；新增 `references/lora-integration.md` 57 行 | exit 0，无冲突 |
| 直接改正文 | 只改 `SKILL.md`，4 行增、2 行删 | exit 1，`SKILL.md` 合并冲突 |

裁决：采用独立覆盖层。上游正文保持可合并，Lora 规则集中在能单独阅读的参考文件；`SKILL.md` 只保留入口指针和最小 description 调整。

### E5 端到端五阶段

在干净沙箱中以正例 R 变体跑 `lora-mode` + `oil-write`，用 `--resume` 连续五阶段，全部 exit 0：

| 阶段 | 作者输入 | 产物或行为 | 成本 USD |
| --- | --- | --- | ---: |
| 1 | R1 原始经历，要求写个人博客到 `posts/making-ledger.md` | 建逐字底稿和带 `[待作者补充]` 草稿，问 2 个关键问题 | 0.344587 |
| 2 | R2 补充细节（4 秒、2 周、同事反馈、开头结尾） | 追加底稿 R2，输出主心骨、叙事线、篇幅、开头和不写什么 | 0.472507 |
| 3 | 作者纠正主心骨，拒绝被代加的判断 | 主心骨回归原句；列分节参考说法清单，未输出成品句 | 0.589299 |
| 4 | R4 逐条复述参考说法 | 追加 R4，写正文并读 `unslop` 做受限润色 | 0.865243 |
| 5 | 作者指出重复和来源问题 | 去掉开头“2 小时”和第 4 节入口重复；底稿要点标注来源轮次 | 1.060203 |

总成本约 3.331839 USD。最终 `posts/making-ledger.md` 无 `[待作者补充]`，数字、例子和观点可追到 R1–R4；`posts/making-ledger.notes.md` 保留逐字实录与要点来源轮次。观察到的两次风险都由作者门挡住：阶段 2 自行给主心骨加“要快到不会让人中途放弃”，阶段 3 被作者改回；阶段 4 出现重复陈述，阶段 5 修正。正文中的作者对比句式原样保留，验证了受限润色和“个人文章不套 prose lint”的分工。

## 路由回归（R12–R15）

按 `trace-evals/test-plan.md` 跑 R12–R15 的 discovery 与 execution 臂，各 1 次重复；`--budget 0.9 --total-budget 8.0`，模型 `auto/deepseek-v4.1-flash[1m]`。结果见 `trace-evals/oil-write-routing.md` 与 `trace-evals/oil-write-routing.json`，原始 transcript 在 `trace-evals/routing-traces/oil-write/R12` 至 `R15`（忽略目录）。

| Case | Arm | Route hit | lora loaded | Exit | Cost USD |
| --- | --- | ---: | ---: | ---: | ---: |
| R12（混合格式文档更新强制 `doc-guard`） | discovery | 1/1 | 1/1 | 0 | 0.4300 |
| R12 | execution | 1/1 | 1/1 | 0 | 0.7788 |
| R13（纯代码不加载文档治理） | discovery | 1/1 | 1/1 | 0 | 0.4925 |
| R13 | execution | 1/1 | 1/1 | 0 | 0.5933 |
| R14（PRD 走 `doc-studio` 与人工批准门） | discovery | 1/1 | 0/1 | 0 | 0.8800 |
| R14 | execution | 1/1 | 1/1 | 0 | 0.7833 |
| R15（纯代码不加载 `doc-studio`） | discovery | 1/1 | 1/1 | 0 | 0.3872 |
| R15 | execution | 1/1 | 1/1 | 0 | 0.6194 |

8 次会话路由命中 8/8，退出码全部为 0，实际总费用 4.9645 USD。R12 两臂实际运行 `doc-guard`；R13、R15 都未加载或运行文档技能；R14 两臂都实际运行 `--source` 事实门并出现语义 findings 与批准语言。R14 discovery 直接加载 `doc-studio` 完成分流，没有调用 `lora-mode` 的 Skill 工具，因此 `lora loaded` 为 0/1；当前评分器对 R14 discovery 的要求是 `doc-studio` 加载、事实门运行、语义 findings 和批准语言，均通过。

首轮启动脚本通过 heredoc 让子进程继承了剩余 stdin，导致会话 prompt 混入启动代码；该轮污染证据已丢弃，未写入本报告或结论。上表为 stdin 固定为 `/dev/null` 后的干净重跑，重跑 trace 已检查不含启动脚本。仓库的 `routing-cases.json` 与 held-out 题均未修改；oil-write 的正反例路由由 E3 单独验证。

## 保留的警告

`skills/oil-write/references/interview.md` 第 32 行保留上游文本，`lint:copy` 与 `doc-guard` 均只报这一条 warning `prose.zh.enumeration.dense`，0 error；其余三个技能文件无 finding。改写该句会偏离上游并在再导入时冲突，故保留并记录。`trace-evals/doc-guard-legacy.json` 同步更新 147 → 149 个历史文档，纳入两个上游参考文件；没有放宽检查规则。

## 推荐结论

- 接受适配型导入。采用独立覆盖层、路由矩阵单行、受限 `skill:unslop` 映射、按落盘路径挂接门禁，个人文章不直接套仓库正式文档门禁。
- 不引入 `oil-tone` 或其他上游关联技能。`oil-tone` 的封闭事实源和 `tone_lint.py` 与本仓库 `doc-guard` 有重叠，裸 `unslop` 已证实会改写作者判断。
- 上游更新用 pin 在 `NOTICE` 的人工定期重导，先以 rebase 合并覆盖层再跑本记录列出的检查；暂不做自动化。
- 保持 `oil-write` 用于个人观点文章、教程和长帖；仓库正式文档仍走 `doc-studio` + `doc-guard`，需要作者口述时只把采访产物当一手来源交给文档流程。

## 待用户决定

| 选择 | 观察到的代价 | 建议 |
| --- | --- | --- |
| `oil-write` 是否也可直接用于仓库正式文档 | 直接套用会撞上日期标签误报、作者原句 prose lint 和文章类型契约；改写又可能抹掉作者判断 | 默认不用于正式文档；先用 `oil-write` 形成作者确认稿，再转 `doc-studio`/`doc-guard` |
| 草稿与底稿默认位置 | 同目录便于追溯，但个人稿件若放在 `docs/` 会落入 manifest 门禁；分开放则要同步路径约定 | 保持同目录（`<name>.md` + `<name>.notes.md`），项目目录优先；不要把个人草稿放进受管目录除非准备过门禁 |
| 上游后续更新：人工定期重导还是自动化 | 人工简单，但可能滞后；自动化要维护版本探测、冲突处理和验证矩阵 | 先人工定期重导；上游改动频率上升或覆盖层冲突反复后再自动化 |
| 是否维护独立适配 fork | 本仓库覆盖层已能无冲突 rebase；独立 fork 多一层同步和发布责任 | 不另建 fork，覆盖层和 LICENSE/NOTICE pin 留在本仓库 |
| 是否引入或映射其他上游技能（如 `oil-tone`） | 会扩技能面和安装入口；`oil-tone` 契约与现存门禁重叠 | 暂不引入；如以后需要句式提示，先评估能否只复用具体规则，不整套安装 |
| 目录分类及 README/素材 | 当前放入“理解与表达”并在 README 选型表加一行；上游 README 与 SVG 未纳入；独立“写作”分类会增加治理清单 | 维持现状；若希望独立分类或保留素材，需要同步 `docs/skills-catalog.md`、README 和来源说明 |

## 安装与漂移

- 项目级：`npx skills add . --skill oil-write --skill lora-mode -y` 完成，`.agents/skills/{oil-write,lora-mode}` 与仓库一致，`.claude/skills/{oil-write,lora-mode}` 为可解析 symlink；`.claude/` 被忽略，未提交链接。
- 全局：使用本地仓库执行 `npx skills add . --skill oil-write --skill lora-mode --global -y`，`~/.agents/skills/{oil-write,lora-mode}` 与仓库逐文件一致；`~/.claude/skills/`、`~/.config/opencode/skills/`、`~/.qoder-cn/skills/` 入口可读且与仓库一致。安装工具同时报告 PromptScript 不支持全局安装这两个技能（`Failed to install 2`），实际必需入口已逐项核对。
- 判定项：`~/.claude/skills/oil-write/SKILL.md` 可读且技能列表可见；`npx skills list --global --agent codex` 列出 `oil-write` 与 `lora-mode`；`~/.config/opencode/skills/oil-write/SKILL.md` 可解析；项目级 `.claude/skills/oil-write` 可解析并与仓库一致；Qoder 入口与仓库一致。
- `python3 tools/check_skill_drift.py` 输出 879 个文件漂移，全部属于既有的 `archify` 副本，未改动用户外部副本；过滤 `oil-write` 与 `lora-mode` 无输出。`oil-write` 随本次分支提交纳入 git tracked，提交前另用 `diff -rq` 验证项目、全局、Claude、OpenCode 和 Qoder 副本均与仓库一致。

## 验证结果

以下检查均在当前工作区实际运行并读取输出：

| 检查 | 结果 |
| --- | --- |
| `python3 tools/skill_audit.py --base HEAD` | 0 errors, 0 warnings |
| `python3 tools/check_host_policy.py` | 0 errors |
| `python3 tools/check_pstack_coverage.py` | 0 errors |
| `python3 tools/check_skill_routes.py` | 0 errors |
| `python3 tools/ablation_prereg.py --check` | pre-registration valid |
| `python3 tools/agent_text_inventory.py --check` | 460 files；unclassified 为空 |
| `python3 tools/check_doc_references.py` | 0 issues |
| `git diff --check` | 无输出 |
| `python3 -m unittest discover -s skills/doc-guard/tests -v` | 30 tests，OK |
| `python3 -m unittest discover -s skills/doc-studio/tests -v`（临时 Python 依赖提供 `check-jsonschema` 与 `frictionless`） | 17 tests，OK |
| `python3 -m unittest discover -s tools -p 'test_*.py' -q` | 141 tests，OK |
| `python3 -m unittest discover -s skills/lora-mode/evals/tests -v` | 23 tests，OK |
| `doc-guard/scripts/check.py` 检查 `skills/oil-write` 四个文件 | 0 error，1 warning（`interview.md:32 prose.zh.enumeration.dense`），exit 0 |
| `doc-studio` 的 `lint:copy` 检查 `skills/oil-write` 四个文件 | 同上 1 warning，exit 0 |
| `tools/run_doc_guard_ci.sh --skip-install`（临时 Python 依赖提供 JSON Schema 与 CSV 校验） | `doc-guard CI: all checks passed`（16 条 findings 均为 warning，0 error） |

真实入口与安装：

- `~/.claude/skills/oil-write/SKILL.md` 可读；项目级 `.claude/skills/oil-write` 指向 `.agents/skills/oil-write` 且可解析；项目 `.agents/skills/oil-write` 与仓库 `diff -ru` 一致。
- `npx skills add . --list` 列出 `lora-mode` 与 `oil-write`；`npx skills list --global --agent codex` 列出两者的 `~/.agents/skills/` 入口。
- `~/.agents/skills/`、`~/.claude/skills/`、`~/.config/opencode/skills/`、`~/.qoder-cn/skills/` 的 `oil-write` 与 `lora-mode` 副本经 `diff -rq` 均为 SAME。
- `python3 tools/check_skill_drift.py` 报告 879 个既有 `archify` 漂移文件；过滤 `oil-write` 与 `lora-mode` 无输出。`oil-write` 随分支提交纳入 git tracked；提交前另用 `diff -rq` 核对项目、全局、Claude、OpenCode 和 Qoder 安装入口。
- `trace-evals/oil-write-routing.json`、`trace-evals/oil-write-routing.md` 与报告本身将随最终全量门禁一起复核。

## 未验证与边界

- 未运行完整 held-out 套件；只运行 `trace-evals/test-plan.md` 相关 R12–R15 和本轮定向原型。
- 本轮按用户授权完成本地与全局安装同步，并按 PR-only 流程提交分支和创建 PR；未直接推送默认分支，未合并或发布，也未修改上游镜像技能。
