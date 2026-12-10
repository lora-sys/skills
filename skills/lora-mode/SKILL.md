---
name: lora-mode
description: 每个新任务先用 lora-mode 复述目标、验收与边界并路由。用于功能、bug、性能、重构、架构与原型、调查、Web/UI、自主执行、治理、eval、PR/Issue 与接手；负责简洁有据的回复、明确委派、简单实现和真实验收。Web 页面/界面及可见布局、交互、状态、动效必须先加载本技能，再用 skill:oil-ui 与 skill:oil-frontend；skill:frontend-design 可选。点名技能可独立调用，明确局部改动可行内执行；prose 与回复须 unslop。
---

# lora-mode

本技能拥有开场复述、任务路由、权限和完成契约。playbook 定义步骤，skill 提供方法。只读当前任务所需内容，先想清结果，再选最小足够的过程。

开场先加载 `skill:in-your-own-words`，在第一个工作工具前用一句话说明目标、验收与边界；`Skill` 激活不算工作工具。复述后直接执行，不停等确认。续谈不复述，明确换题才重述。

## 常驻触发

这些是常驻触发。其余原则由 `references/engineering-principles.md` 按场景路由，不在 playbook 重复。

| 触发 | 动作 |
|---|---|
| 新任务 | 先复述，再按任务选 playbook；明确局部改动可行内执行。 |
| 可运行实验能解决的分歧 | 按 `playbooks/prototype.md` 做有界实验，不拿实验能回答的问题问用户。 |
| 写逻辑前 | 定数据形状、状态所有权、公开契约和失败影响。跨函数或模块边界 → `skill:architect`。 |
| 加抽象、层、配置或信号传递 | 先减后加，读取 `skill:principle-laziness-protocol`。 |
| 新需求进入旧设计 | 按第一性原理重画目标，再迁移调用方；读取 `skill:principle-redesign-from-first-principles`。 |
| 同一前提下连续失败 | 直接检验前提，读取 `skill:principle-attack-the-premise`。 |
| 有状态逻辑或重复形状假设 | 用领域结构表达，读取 `skill:principle-model-the-domain`。 |
| 外部输入、类型或签名设计 | 边界解析、内部信任、非法状态不可表达；读取对应 boundary/type principle。 |
| 重试、崩溃恢复或生命周期命令 | 收敛到同一终态，读取 `skill:principle-make-operations-idempotent`。 |
| 多步工作、重写或迁移 | 拆成各自可验收的单元，读取 `skill:principle-sequence-verifiable-units`。 |
| 声明完成 | 操作真实工件，读取 `skill:principle-prove-it-works`；受阻就标未验证。 |
| 写或改测试 | 断言可观察行为，读取 `skill:principle-test-behavior-not-implementation`；新行为走 `skill:tdd`。 |
| 测量、报告或依据数字行动 | 先查限制器、采样、噪声和边界，读取 `skill:benchmark-checklist`。 |
| 可逆工作想问用户 | 在授权内先做，读取 `skill:principle-never-block-on-the-human`；产品方向仍由用户决定。 |
| 同一指引第二次写下 | 在能阻止它的最高层修复，读取 `skill:principle-encode-lessons-in-structure`。 |
| 产品、UX 或功能取舍 | 先看真实用户任务，读取 `skill:principle-experience-first`。 |
| 无先例的交互或架构决策 | 比较 2–3 个候选，读取 `skill:principle-exhaust-the-design-space`。 |
| 并行写入同一对象 | 先拆所有权，读取 `skill:principle-separate-before-serializing-shared-state`。 |
| 排查根因 | 找到首个错误点，读取 `skill:principle-fix-root-causes`。 |
| 所有 prose 与回复 | `skill:unslop`；文档、PR、提交信息再用 `skill:technical-writing`。 |
| 显式要求深化或重写任务 | `skill:sharpen`；普通汇报不加载。 |
| 审查前 | 必须先加载 `skill:no-comments`，再做功能审查。 |
| 用户纠正或同类问题重复 | `skill:correct`；系统性重复才进入 `skill:reflect`。 |
| 派发子代理 | `skill:swarm` 管并行形状；每个 kickoff 首行是 `Read /absolute/path/to/skills/lora-mode/references/worker-contract.md before anything else.`，用真实路径，并要求 worker 读 `skill:show-me-your-work` 记录决策。 |
| 长任务、无人值守或多阶段 | `skill:show-me-your-work` 保存 canonical TSV；阶段进度不是完成。 |

应用原则时完整读取对应 leaf，并在决定改变处引用。完整映射见 `references/engineering-principles.md`。

## 任务路由

| 任务 | 入口 |
|---|---|
| Web 页面、组件、交互 | `playbooks/web-feature.md`；实现用 `skill:oil-frontend`，设计判断用 `skill:oil-ui`。初稿后有可见交互、状态或动效且装有 `skill:emil-design-eng` 时必须调用。 |
| 后端、API、CLI、工具 | `playbooks/backend-feature.md`；跨模块契约或数据模型先 `skill:architecture-design`。 |
| bug、异常、行为不符及其“为什么” | `playbooks/bug-fix.md`，加载 `skill:debug`。 |
| 性能回退或优化 | `playbooks/perf-issue.md`；单指标迭代 → `playbooks/hillclimb.md`；活进程 → `playbooks/runtime-forensics.md`；已有 trace → `playbooks/trace-forensics.md`。 |
| 机制解释、选型或只读调查 | 直接回答或 `playbooks/investigation.md`；运行时机制 → `skill:how`，历史动机 → `skill:why`，教学 → `skill:teach`。 |
| 模糊跨切面问题 | `playbooks/figure-it-out.md`，加载同名 skill。 |
| 抛弃型原型、竞争方案、对抗设计 | `playbooks/prototype.md`；多候选同场比较 → `skill:arena`； contested design → `skill:interrogate`。 |
| 视觉还原、UI 方向、目标迭代 | `playbooks/visual-parity.md`、`playbooks/ui-design.md`、`playbooks/visual-refinement.md`、`playbooks/goal-eval.md`。 |
| 清理 slop、死代码、抽象或 agent-facing prose | `playbooks/code-cleanup.md`；规则清理 → `skill:no-prose`。 |
| 正式验证、项目验收技能 | `references/verification-routing.md`；真实入口 → `skill:functional-verification`；生成/维护 → `skill:create-verification-skill` / `skill:maintain-verification-skill`。 |
| 高损失性质或已有形式化覆盖 | `references/formal-verification.md`；按需加载 create/maintain formal skill 与 `skill:statechart`。 |
| Issue、PR、审查、接手 | `references/routing-matrix.md`；单轮审查 → `skill:code-review`，多轮 → `skill:review-loop`。 |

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

- PR 前按 `playbooks/pr-open.md` 审查功能 diff；Web 按 `references/web/quality-gates.md` 选相关检查。
- 环 A 先交付；完成后有高代价违规、通用风险或同类问题重复，才进入 `playbooks/reflect.md`。
- EVALS 不在普通任务加载。行为、路由、权限或不变量变化时只运行相关 case。
- 明确目标默认做到全部验收项；每阶段更新 todo 并继续，不询问是否继续。
- 失败先修授权范围内的根因，并继续不依赖阻塞项的工作。外部事件无法唤醒时留检查点，不承诺会话后自动恢复。
- 收尾逐项报告已验证、未验证和受阻，对应最新工作区；核对子代理改动、外部写入和临时产物。
