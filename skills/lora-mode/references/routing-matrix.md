# 专项路由矩阵

主文件负责常驻触发，本文件负责专项和宿主路由。按最终交付物选择入口，同任务后续消息保持当前路由。只用当前环境存在的 skill；缺失时报告，不静默替换。

## 常驻思考层

非平凡任务先选下面的任务入口，再按 `playbooks/pyramid-thinking.md` 加载 `skill:pyramid-thinking`。输入用 `frame`，分析与方案用 `analyze`，结论用 `express`，视觉交付用 `present`；证据冲突时回到 `analyze`。单一事实、机械编辑和无判断的局部修改跳过。显式金字塔请求直接加载该技能，不替代任务专属流程。

## 工程与验证

| 场景 | 入口 |
|---|---|
| 从零构思产品、判断可行性、看竞品、定 MVP 或初选技术栈 | `skill:brainstorm`；只讨论产品时不进入实现 |
| 数据结构、类型与签名、状态、外部输入、重构和测试 | `skill:engineering-principles`，按 `references/engineering-principles.md` 选择当前语言和场景 |
| 跨模块、公开接口、数据模型 | `skill:architecture-design`，具体类型和约束按 `skill:engineering-principles` 落实 |
| 多候选同场比较、race、bakeoff | `skill:arena` |
| 竞争设计、对抗审查、找盲点 | `skill:council` |
| 并行切片、race、gauntlet | `skill:swarm`，并遵循 `references/worker-contract.md` |
| 新行为或测试驱动开发 | `playbooks/backend-feature.md` / `playbooks/web-feature.md`；回归测试先行见 `playbooks/bug-fix.md` |
| TypeScript 类型、签名或模式 | `skill:engineering-principles`（TypeScript 规则） |
| 真实入口验收 | `skill:functional-verification` |
| 生成项目验收技能 | `skill:create-verification-skill` |
| 维护项目验收技能 | `skill:maintain-verification-skill` |
| 测量、速度或吞吐声明 | `skill:debug`，再走 `playbooks/perf-issue.md`；先过 [benchmark checklist](../../debug/references/benchmark-checklist.md) |
| 性能回退、优化 | `playbooks/perf-issue.md`；单指标迭代 → `playbooks/hillclimb.md` |
| 活进程 CPU、内存、事件循环或 CDP | `playbooks/runtime-forensics.md` |
| 已有 trace、heap 或性能日志 | `playbooks/trace-forensics.md`，不重跑覆盖原始 artifact |
| diff 的调用方与潜在影响 | `references/blast-radius.md` |
| 并发、租约、重试、不变量、一致性、资源或授权风险 | `references/verification-routing.md`，复用已有项目检查 |
| 生成形式化验证技能 | `skill:create-formal-verification-skill` |
| 维护已有形式化验证 | `skill:maintain-formal-verification-skill` |
| TLA+ 状态模型或 Lean 证明审计 | `skill:statechart` |
| 模糊跨切面问题 | `playbooks/figure-it-out.md`，加载 `skill:figure-it-out` |
| 多阶段、多 PR 或落地顺序 | `playbooks/multi-phase-plan.md` |
| 目标、分数或质量迭代 | `playbooks/goal-eval.md` |
| 抛弃型原型 | `playbooks/prototype.md` |

## 代码、文档与审查

| 场景 | 入口 |
|---|---|
| 审查前 | 必须先加载 `skill:no-comments`，再做功能审查 |
| 单轮代码审查 | `skill:code-review` |
| 多轮独立审查与修复 | `skill:review-loop` |
| 跨 provider 评审 | `skill:council` |
| 注释清理 | `references/comment-review.md`，加载 `skill:no-comments` |
| 行为保持的重构、拆函数、提取命名步骤 | `playbooks/code-cleanup.md`；不得使用 `ROUTE: inline` |
| 普通知识解释，不涉及代码库 | 直接回答并定稿前 `skill:unslop`；不要加载 `skill:how` |
| 死代码、无用抽象、重复实现 | `playbooks/code-cleanup.md` |
| agent-facing prose、规则或文档 | `skill:no-prose`；仓库范围清理走 `playbooks/code-cleanup.md` |
| 用户纠正或重复错误 | `skill:correct` |
| 系统性复盘 | `playbooks/reflect.md`；教训捕获见 `playbooks/skill-authoring.md` |
| 捕获用户工作方式 | `references/automate-me.md` |
| 写或改 skill | `playbooks/skill-authoring.md` |
| 仓库文档起草、改写、审稿或格式修复 | `playbooks/documentation.md` + `skill:doc-guard`；只修格式时跳过起草步骤 |
| 技术文档 | `skill:technical-writing`，定稿前 `skill:unslop` 与 `skill:doc-guard` |
| 作者本人观点文章、教程、长帖（从零采访） | `skill:oil-write` + `skill:pyramid-thinking`；润色按该技能的 Lora 集成契约用受限 `skill:unslop`；写入仓库文档另走 `playbooks/documentation.md` |
| 根据已确认底稿直接成文 | `skill:oil-write` + `skill:pyramid-thinking`；oil-write 保留作者原话与复述规则，pyramid-thinking 负责主心骨、结构、顺序和逻辑检查；不得重新采访，缺原话用待补标记继续交付正文 |
| 复杂问题分析、决策汇报、文章结构或结论先行表达 | `skill:pyramid-thinking`，按 `playbooks/pyramid-thinking.md` 从输入到产出分阶段使用；仓库文档用 `skill:doc-guard` 核对，采访文章用 `skill:oil-write` |
| 审查意见与工程文档 | `skill:engineering-writing`，定稿前 `skill:unslop` 与 `skill:doc-guard` |
| 所有 prose 与回复 | `skill:unslop` |
| 显式深化或重写任务 | `skill:sharpen` |
| 用户目标复述或简单人话 | `skill:in-your-own-words` |
| 领域术语与相邻领域重构 | `skill:reframe` |

## Web、可视化与专项

| 场景 | 入口 |
|---|---|
| 新功能流程、操作简化、误操作与中断恢复 | `skill:oil-ux`；需要界面时转 `skill:oil-ui` 与 `skill:oil-frontend` |
| Web 页面、组件或交互 | `playbooks/web-feature.md`；流程先经 `skill:oil-ux`，`skill:oil-ui` 设计，`skill:oil-frontend` 实现 |
| 动效、转场、滚动编排与手感排查 | `skill:oil-motion-effect`，真实入口验收用 `skill:functional-verification` |
| 初稿后的交互、状态或动效 | `skill:emil-design-eng` |
| 视觉方向 | `playbooks/ui-design.md`，可选 `skill:frontend-design` |
| 截图还原或像素对齐 | `playbooks/visual-parity.md`、`playbooks/visual-refinement.md` |
| 教学 HTML | `playbooks/teaching-page.md`，加载 `skill:interactive-teaching-page` |
| 架构图、流程图或交互式讲解页 | `skill:archify` |
| HTML 报告或分享页 | `skill:html-communication` |
| 演示文稿 | `skill:presentation-builder` |
| 图像生成或编辑 | `skill:generate-image` |
| Lora 风格插画 | `skill:lora-visual` |
| loraSys 图标选择、品牌标与地图 pin | `skill:lora-icons` |
| 多文档目标与约束共识 | `skill:grill-me-with-docs` |
| 开源方案调查 | `skill:github-gem-seeker` |

## 调查、协作与生命周期

| 场景 | 入口 |
|---|---|
| 机制如何运行 | `skill:how`；需仓库取证 → `playbooks/investigation.md` |
| 历史设计动机 | `skill:why`，读 commit、PR 和讨论并标记推断 |
| 系统教学 | `skill:teach` |
| 跨会话恢复 | `skill:recall`，再走 `playbooks/session-pickup.md` |
| 长任务或无人值守 | `playbooks/autonomous-run.md`，加载 `skill:show-me-your-work` |
| 多 PR 自主验证，不合并 | `playbooks/autopilot-stack.md` |
| 已授权合并的多 PR 自主执行 | `playbooks/autopilot-full.md`；没有合并授权时用 stack |
| 派发子代理 | `skill:swarm`；worker 读 `skill:show-me-your-work` 记录轨迹 |
| 明确暂停 | `playbooks/pause-safely.md` |
| 安装与发现 | `skill:setup-lora-skills` |
| 使用帮助 | `skill:lora-help` |
| 远端安装、测试或服务检查 | `skill:remote-dev` |
| Issue 起草 | `skill:issue-draft` → `playbooks/issue-draft.md`，正文用 `skill:why` 和 `skill:how` |
| 外部 Issue 分诊 | `playbooks/issue-triage.md` |
| PR 起草、创建或正文更新 | `skill:pr-open` → `playbooks/pr-open.md`，正文用 `skill:why` 和 `skill:how` |
| PR 审查 | `playbooks/pr-review.md` |
| PR 跟进 | `playbooks/pr-babysit.md` |
| 证据媒体进 PR | `playbooks/file-pr.md`，加载 `skill:file-upload` |
| GitHub 评论归属 | `skill:leaving-pr-comments` |
| 旧 PR 更新评估 | `skill:modernize` |
| 接手遗留工作 | `playbooks/takeover.md` |
| 发布或静态站发布 | `playbooks/publish.md`、`playbooks/static-site-release.md` |
| 合并后清理 | `playbooks/post-merge-cleanup.md` |
| 项目初始化或 AGENTS.md | `references/codebase-governance.md`、`references/project-agents-md.md` |
| 宿主工具、目录或 transcript 差异 | `references/host-adapters.md` |
| 原则选择 | `skill:engineering-principles`，覆盖全部 24 条原则与 TypeScript 规则 |

## 边界

- 可见 Web/HTML 交付先进入 `skill:lora-mode`，再选 playbook；专项 skill 是下游方法，不是绕过路由的入口。
- 纯图像资产且无共享结构变化时可直调 `skill:lora-visual` 或 `skill:generate-image`。
- 真实 bug 必须加载 `skill:debug`。机制解释、历史动机和 bug 根因是不同问题，不混用入口。
- 浏览器、桌面、文档或表格任务先读 `references/platform-capabilities.md`，普通仓库任务跳过。
- 没有合适路线时选最近 playbook 并说明假设，不创造新流程。
