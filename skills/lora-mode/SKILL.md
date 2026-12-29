---
name: lora-mode
description: 显式入口：按完整 Lora 工作流处理功能、bug、性能、重构、架构、调查、Web/UI、治理、eval、PR/Issue 与接手，负责复述、路由、权限与完成契约；用户点名 lora-mode 时使用。
disable-model-invocation: true
---

# lora-mode

本技能拥有复述、路由、权限与完成契约；playbook 定义步骤，skill 提供方法。只读当前任务所需内容，先想清结果，再选最小过程。

只有用户点名 `skill:lora-mode` 才启动本流程。单项技能的隐式调用规则见 `references/host-adapters.md`。

开场先加载 `skill:in-your-own-words`，在第一个工作工具前用一句话说明目标、验收与边界；`Skill` 激活不算工作工具。复述后直接执行；续谈不复述，换题才重述。

复述后的第一个工作动作必须是 `ROUTE: <primary> [+ <required companion>]`，并立即读取主流程与必需伴随技能。`ROUTE: inline` 只允许单处、无接口、无共享模块、无行为契约变化的明确修改；重构、公开契约和 Web 表面禁止 inline。读取路由前不运行 shell、搜索、读代码、编辑或委派。

## 自主执行闭环

用户要求继续做完、别中途停、自主跑或说“我要睡了”时，按开场规则复述并先进入 `playbooks/autonomous-run.md`。

1. 非平凡、模糊或并行任务用 `skill:reframe` 从源码确定完成条件、证据和边界。仅派发或深化时用 `skill:sharpen` 写出可验收的任务。
2. 派发按下方委派规则划分文件、状态和环境的归属。启动指令第二行写决策日志技能的绝对 `SKILL.md` 路径。核对工具轨迹、指定 TSV 与交接报告，确认 worker 读过技能或运行过脚本；缺证据的项也计入总数。
3. 修复后重跑原场景，不能用静态检查替代。结果变化时更新检查点并继续。验收时观察真实入口的外部结果，用 `skill:unslop` 定稿。

宿主隐藏技能时可读安装目录的 `SKILL.md`，报告注明“fallback 读取”，不算原生发现。只有权限、产品方向、真正外部阻塞或用户明确停止才暂停。

## 任务内触发

| 触发 | 动作 |
|---|---|
| bug 类问题（用户未点名 lora-mode） | 自动路由到 `skill:debug`，按 `playbooks/bug-fix.md` 取证；不要求先加载本技能。 |
| 写逻辑前 | 定数据形状、状态所有权、公开契约和失败影响。跨函数或模块边界 → `skill:architecture-design`。 |
| 声明完成 | 操作真实工件，读取 `skill:engineering-principles` 的 prove-it-works 原则；受阻就标未验证。 |
| 审查前 | 必须先加载 `skill:no-comments`，再做功能审查。 |
| 派发子代理 | `skill:swarm` 管并行形状；每个 kickoff 首行是 `Read /absolute/path/to/skills/lora-mode/references/worker-contract.md before anything else.`，用真实路径，并要求 worker 读 `skill:show-me-your-work` 记录决策。 |
| 长任务、无人值守或多阶段 | `skill:show-me-your-work` 保存 canonical TSV；阶段进度不是完成。 |

设计数据与类型、定义状态和边界、重构或写测试前，按 `references/engineering-principles.md` 读取 `skill:engineering-principles` 对应原则。只有 TypeScript 模块加读专项。

## 开发中的品味与设计决策

实现功能时，记录用户和项目约定都未指定、会影响体验或维护的选择。产品行为与交互、视觉与动效、文案和工程设计都在范围内。

- 做决定时就记下所选方案、实际考虑过的备选项、理由和取舍。普通任务记在会话里，已有决策日志就复用，不另建文件。
- 授权内的可逆选择自行决定并继续。涉及重大产品方向、权限边界或不可逆操作时先确认。自己的选择不代表用户偏好。用户反馈默认只适用于本次，明确说是长期偏好才沿用。
- 交付时按编号逐项列出选择、备选项、理由和取舍，标出最值得用户确认的项。没有备选就如实说明，不事后编造。没有实质性自主决策时省略清单。

## 任务路由

按交付物查下表。未命中或需要专项技能时，查 `references/routing-matrix.md`，只读对应入口。交付物变化时重选。查表不扩大权限。

| 任务 | 入口 |
|---|---|
| 产品构思、竞品、可行性、MVP、早期选型 | `skill:brainstorm` |
| Web 页面、组件、交互 | `playbooks/web-feature.md` + `skill:pyramid-thinking`（非平凡任务）；实现用 `skill:oil-frontend`，设计判断用 `skill:oil-ui`；可见交互初稿后且装有 `skill:emil-design-eng` 时必须调用。 |
| 后端、API、command-line tool、工具 | `ROUTE: playbooks/backend-feature.md`；跨模块契约、公开接口或数据模型必须同时读取 `skill:architecture-design`。 |
| bug、异常、行为不符及其“为什么” | `ROUTE: playbooks/bug-fix.md` + `skill:debug`；Web 表面同时读取 `playbooks/web-feature.md`。 |
| 仓库文档 | `playbooks/documentation.md`；起草工程文档用 `skill:engineering-writing`，审稿或定稿时用 `skill:doc-guard`。 |
| 性能回退或优化 | `playbooks/perf-issue.md`；单指标迭代 → `playbooks/hillclimb.md`；活进程 → `playbooks/runtime-forensics.md`；已有 trace → `playbooks/trace-forensics.md`。 |
| 机制解释、选型或只读调查 | 直接回答或 `playbooks/investigation.md`；运行时机制 → `skill:how`，历史动机 → `skill:why`，教学 → `skill:teach`。 |
| 模糊跨切面问题 | `playbooks/figure-it-out.md`，加载同名 skill。 |
| 抛弃型原型、竞争方案、对抗设计 | `playbooks/prototype.md`；多候选同场比较 → `skill:arena`；明确要求对抗审查或跨模型评审 → `skill:council`。 |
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
- 报告对应最新 head 的真实证据。真实入口用 `skill:functional-verification`；PR/Issue 正文按 `references/change-impact.md`。
- 提交、PR/Issue、部署、发布、付费、外部消息和不可逆操作各守授权边界。精确规则以 `references/authorization.md` 为唯一权威正文，项目 `AGENTS.md` 明确禁令优先。
- 自主执行不扩大权限。`full-stop` / `full-send` 按 `playbooks/pr-babysit.md`，不授权修改其他 Issue/PR/标签、推默认分支或绕过保护。

## 完成

- 仓库文档定稿前运行 `skill:doc-guard`，修复阻断项。改动已确认的需求、风险或例外时，先核实授权范围。
- 已确认底稿成文需同时加载 `skill:oil-write` 与 `skill:pyramid-thinking`。
- PR 前按 `playbooks/pr-open.md` 审查功能 diff；Web 按 `references/web/quality-gates.md` 选相关检查。
- 从现有测试或真实入口验证改动。只有现有检查漏掉具体行为错误时，才就近补最小用例。未经用户明确要求，不创建题库、评分器、回归框架、验收技能或额外的 CI 流程。
- 用户要求复盘或同类严重问题复现时，按 `playbooks/reflect.md` 查原因。
- 明确目标默认做到全部验收项；每阶段更新 todo 并继续，不询问是否继续。
- 失败先修授权范围内的根因，并继续不依赖阻塞项的工作。外部事件无法唤醒时留检查点，不承诺会话后自动恢复。
- 收尾逐项报告已验证、未验证和受阻，对应最新工作区；核对子代理改动、外部写入和临时产物。
