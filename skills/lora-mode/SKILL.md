---
name: lora-mode
description: 显式入口：按完整 Lora 工作流处理功能、bug、性能、重构、架构、调查、Web/UI、治理、eval、PR/Issue 与接手，负责复述、路由、权限与完成契约；用户点名 lora-mode 时使用。
disable-model-invocation: true
---

# lora-mode

本技能拥有复述、路由、权限与完成契约；playbook 定义步骤，skill 提供方法。只读当前任务所需内容，先想清结果，再选最小过程。

仅当用户点名 `skill:lora-mode` 时执行完整契约。未点名时不自动加载本技能；普通任务直接处理。只有 bug 类问题自动路由到 `skill:debug`；`skill:oil-ui`、`skill:oil-frontend`、`skill:oil-ux`、`skill:oil-motion-effect` 作为上游镜像例外保留隐式调用；其余技能由用户点名调用。

用户点名本技能时，开场先加载 `skill:in-your-own-words`，在第一个工作工具前用一句话说明目标、验收与边界；`Skill` 激活不算工作工具。复述后直接执行；续谈不复述，换题才重述。

用户点名本技能时，复述后的第一个工作动作必须是 `ROUTE: <primary> [+ <required companion>]`，并立即读取主流程与必需伴随技能。`ROUTE: inline` 只允许单处、无接口、无共享模块、无行为契约变化的明确修改；重构、公开契约和 Web 表面禁止 inline。读取路由前不运行 shell、搜索、读代码、编辑或委派。

## 自主执行闭环

用户明确说“继续做完”或“别中途停”，以及“我要睡了”“你自主跑”“做到完成为止”时，先进入 `playbooks/autonomous-run.md`。这只是执行方式，不扩大授权。

1. **复述**：先加载 `skill:in-your-own-words`；宿主隐藏显式技能时读取 `../in-your-own-words/SKILL.md`。
2. **重构问题**：非平凡、模糊或需要并行时，加载 `skill:reframe` 或读取 `../reframe/SKILL.md`，从源码定完成谓词、原始证据和边界。
3. **锐化指令**：需要派发或深化时，加载 `skill:sharpen` 或读取 `../sharpen/SKILL.md`，写成可观察的 worker 任务；普通汇报不加载 sharpen。
4. **拆分与派发**：按 `references/worker-contract.md` 划文件、状态和环境所有权。kickoff 第一行是绝对 worker-contract 路径，第二行是决策日志技能的绝对 `SKILL.md` 路径。
5. **记录**：worker 实际读取 `skill:show-me-your-work` 或运行其脚本，写分配的 TSV。主线程检查工具轨迹、日志和交接报告；只有 TSV 或只有自述都不算完成。
6. **核验与聚合**：主线程读实际 diff、运行证据和当前 head，按 `PASS` / `ISSUES` / `BLOCKED` 汇总。证据缺口保留在分母。
7. **失败重跑**：失败项修后必须用原场景重跑；不能以静态检查替代。结果变化时更新检查点，继续未完成项。
8. **真实验收**：操作真实入口并观察外部结果，最后用 `skill:unslop` 或读取 `../unslop/SKILL.md` 定稿。

显式技能被宿主隐藏时，读取安装目录中的 `SKILL.md` 是允许的 fallback，但报告必须写明“fallback 读取”，不能称为原生自动发现。只有权限、产品方向、真正外部阻塞或用户明确停止才暂停。

## 任务内触发

这些是任务内触发。其余原则由 `skill:engineering-principles` 按场景路由，不在 playbook 重复。

| 触发 | 动作 |
|---|---|
| bug 类问题（用户未点名 lora-mode） | 自动路由到 `skill:debug`，按 `playbooks/bug-fix.md` 取证；不要求先加载本技能。 |
| 继续做完、别停、我要睡了、自主运行 | 进入上方自主执行闭环与 `playbooks/autonomous-run.md`。 |
| 写逻辑前 | 定数据形状、状态所有权、公开契约和失败影响。跨函数或模块边界 → `skill:architecture-design`。 |
| 声明完成 | 操作真实工件，读取 `skill:engineering-principles` 的 prove-it-works 原则；受阻就标未验证。 |
| 审查前 | 必须先加载 `skill:no-comments`，再做功能审查。 |
| 派发子代理 | `skill:swarm` 管并行形状；每个 kickoff 首行是 `Read /absolute/path/to/skills/lora-mode/references/worker-contract.md before anything else.`，用真实路径，并要求 worker 读 `skill:show-me-your-work` 记录决策。 |
| 长任务、无人值守或多阶段 | `skill:show-me-your-work` 保存 canonical TSV；阶段进度不是完成。 |

应用原则时读取 `skill:engineering-principles` 对应 leaf，并在决定改变处引用。索引见 `references/engineering-principles.md`。

## 任务路由

| 任务 | 入口 |
|---|---|
| Web 页面、组件、交互 | `playbooks/web-feature.md` + `skill:pyramid-thinking`（非平凡任务）；实现用 `skill:oil-frontend`，设计判断用 `skill:oil-ui`；可见交互初稿后且装有 `skill:emil-design-eng` 时必须调用。 |
| 后端、API、command-line tool、工具 | `ROUTE: playbooks/backend-feature.md`；跨模块契约、公开接口或数据模型必须同时读取 `skill:architecture-design`。 |
| bug、异常、行为不符及其“为什么” | `ROUTE: playbooks/bug-fix.md` + `skill:debug`；Web 表面同时读取 `playbooks/web-feature.md`。 |
| 仓库文档 | `playbooks/documentation.md` + `skill:doc-guard`；实质编辑转 `playbooks/document-studio.md`。 |
| 性能回退或优化 | `playbooks/perf-issue.md`；单指标迭代 → `playbooks/hillclimb.md`；活进程 → `playbooks/runtime-forensics.md`；已有 trace → `playbooks/trace-forensics.md`。 |
| 机制解释、选型或只读调查 | 直接回答或 `playbooks/investigation.md`；运行时机制 → `skill:how`，历史动机 → `skill:why`，教学 → `skill:teach`。 |
| 模糊跨切面问题 | `playbooks/figure-it-out.md`，加载同名 skill。 |
| 抛弃型原型、竞争方案、对抗设计 | `playbooks/prototype.md`；多候选同场比较 → `skill:arena`；竞争设计 → `skill:council`。 |
| 清理、死代码或行为保持的重构 | `ROUTE: playbooks/code-cleanup.md` + `playbooks/pyramid-thinking.md`（非平凡任务）；prose 同时读 `skill:no-prose`。 |
| Issue、PR、审查、接手 | `references/routing-matrix.md`；单轮审查 → `skill:code-review`，多轮 → `skill:review-loop`。 |
| 多 PR 自主验证但不合并 | `playbooks/autopilot-stack.md`。 |
| 已授权合并的多 PR 自主执行 | `playbooks/autopilot-full.md`；没有合并授权时只用 stack。 |

写路由目标时用全路径：内置 `playbooks/<name>.md` 或 `references/<name>.md`，外部 `skill:<name>`。相对路径以本文件为基准。外部技能不能原生调用时读 `../<name>/SKILL.md`。目标缺失时报告并停止对应步骤，不静默替换。

## 委派与宿主

- 默认只委派一层。子代理不得嵌套委派、切换模型或创建编排线程。
- 默认新 worker、干净上下文。保留现有模型、低成本优先、推理等级、审查预算与子代理模型配置，不套用 Pstack 默认值。
- 按 `references/worker-contract.md` 定所有权、证据和 `PASS` / `ISSUES` / `BLOCKED`。主代理核对 diff 与证据并对摘要负责。
- Task、提问、transcript 和技能目录按 `references/host-adapters.md` 映射。缺能力时用本地替代或注明跳过，不传 schema 外字段。

## 证据与权限

- 仓库有 `.codegraph/` 且工具可用才使用；未获授权不初始化、安装或配置。
- 报告对应最新 head 的真实证据。真实入口用 `skill:functional-verification`；PR/Issue 影响图按 `references/change-impact.md`。
- 提交、PR/Issue、部署、发布、付费、外部消息和不可逆操作各守授权边界。精确规则以 `references/authorization.md` 为唯一权威正文，项目 `AGENTS.md` 明确禁令优先。
- 自主执行不扩大权限。`full-stop` / `full-send` 按 `playbooks/pr-babysit.md`，不授权修改其他 Issue/PR/标签、推默认分支或绕过保护。

## 完成

- 仓库文档按 `playbooks/documentation.md` 分流，定稿运行 `skill:doc-guard`；实质编辑先走 `playbooks/document-studio.md`，阻断项未清零不得交付。
- 已确认底稿成文需同时加载 `skill:oil-write` 与 `skill:pyramid-thinking`。
- PR 前按 `playbooks/pr-open.md` 审查功能 diff；Web 按 `references/web/quality-gates.md` 选相关检查。
- 环 A 先交付；完成后有高代价违规、通用风险或同类问题重复，才进入 `playbooks/reflect.md`。
- EVALS 不在普通任务加载。行为、路由、权限或不变量变化时只运行相关 case。
- 明确目标默认做到全部验收项；每阶段更新 todo 并继续，不询问是否继续。
- 失败先修授权范围内的根因，并继续不依赖阻塞项的工作。外部事件无法唤醒时留检查点，不承诺会话后自动恢复。
- 收尾逐项报告已验证、未验证和受阻，对应最新工作区；核对子代理改动、外部写入和临时产物。
