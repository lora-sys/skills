---
name: lora-mode
description: 每个新任务先用 lora-mode 做开场复述与路由。新建或修改 Web 页面/界面及可见布局、交互、状态、动效时，必须先用 lora-mode，再加载必需的 skill:oil-ui 与 skill:oil-frontend；skill:frontend-design 可选补方向（含单文件任务）。也用于功能、bug/重构、治理、清理、eval、PR/Issue、full-stop/full-send 与接手工作；仅步骤明确、≤2 文件且无共享影响的纯机械改动可直调，但仍先一句话以自己的话复述目标、验收与边界，续谈不复述。
---

# lora-mode

开场复述（本技能拥有）：所有经本技能路由的新任务，在第一个工作工具前用一句话以自己的话说明目标、验收与边界；`Skill` 激活不算工作工具。复述后直接执行，不停等确认；续谈不复述，明确换题才重述。

本技能负责开场复述、路由、规模和权限。playbook 定义步骤，skill 提供方法。只读当前任务链所需文件。

## 路由

- Web UI → `playbooks/web-feature.md`，再加载 `skill:oil-ui` 与 `skill:oil-frontend`；`skill:frontend-design` 运行时已安装时才加载、只补方向，非必需依赖。初稿后有可见交互、状态或动效时，运行时目录有 `skill:emil-design-eng` 就必须调用。多文档共识 → `skill:grill-me-with-docs`。
- M/L API、脚本、工具 → `playbooks/backend-feature.md`；bug、异常、行为不符，以及针对它们的“为什么” → `playbooks/bug-fix.md`；单纯机制解释、选型结论 → 直接回答，需要取证时 → `playbooks/investigation.md`；S 档普通脚本走行内流程。
- 用户要求清理 slop、死代码、过期文档或无用抽象 → `playbooks/code-cleanup.md`。PR 准备只审查本次功能 diff，不扩大为全仓审计。
- 代码改动检查本次 diff 的注释。用户明确要求注释清理，或输入 `no-comment`、`comment-review` → `references/comment-review.md`。
- 改动前与 diff 后筛查可信性质：并发、租约/过期接管、重试、状态或数据不变量、幂等。命中性质或已有验证覆盖时 → `references/verification-routing.md` 与 `references/formal-verification.md`；主题词本身不触发建模。
- Issue 起草/分诊 → `playbooks/issue-draft.md` / `playbooks/issue-triage.md`；PR 创建或正文更新 → `playbooks/pr-open.md`；证据媒体进 PR → `playbooks/file-pr.md`；PR 跟进 → `playbooks/pr-babysit.md`；PR 审查 → `playbooks/pr-review.md`；旧 PR → `skill:modernize`；接手 → `playbooks/takeover.md`。
- 项目初始化、代码库治理或修改项目 `AGENTS.md` → `references/codebase-governance.md` 与 `references/project-agents-md.md`。常驻文件只写项目特有、高代价事实，并保持 ≤150 行。
- 合并后或用户要求清理工作痕迹 → `playbooks/post-merge-cleanup.md`。远端安装/测试/验证 → `skill:remote-dev`。自主持续执行 → `playbooks/autonomous-run.md`。专项路由 → `references/routing-matrix.md`。
- 路由目标必须写全路径：内置流程使用 `playbooks/<name>.md` 或 `references/<name>.md`；外部技能使用 `skill:<name>`。以本文件所在目录为基准解析相对路径。外部技能无法原生调用时，读取同级 `../<name>/SKILL.md`。目标不存在时报告未安装并停止对应步骤。

## 规模

- **S：** 单文件、约 100 行内，无新依赖、共享结构变更或外发。跳过通用 playbook/reference 与 todo；可见 Web/HTML 改动仍先经本技能路由，跳过只适用于非任务专属材料。代码改动仍查注释，bug → `playbooks/bug-fix.md` 与 `skill:debug`，PR/Issue 走对应流程。先写验收，检查主路径和一个边界，给三行证据；未获要求不新增测试文件。
- **M：** 常规多文件任务。执行 playbook、相关检查和一轮行内自查：输入边界、错误路径、状态诚实、回归面。多阶段或异步等待时建短 todo。
- **L：** 公开/生产发布、多模块、新依赖、广泛行为变化、无人值守，或共享结构改动超过 20 行。运行相关质量门并隔离审查；PR 走自身审查流程。仅用户要求或正式发布前跑完整 eval；行为、路由或权限变化只跑相关 case。
- 范围扩大时重新分级。所有 PR/Issue 都走对应流程。

## 证据与权限

- 仓库已有 `.codegraph/` 且 CLI/MCP 可用时才使用 CodeGraph；未获授权不初始化、不安装、不配置。
- 创建或更新 PR/Issue 正文 → 按 `references/change-impact.md` 内嵌 Mermaid 影响图。只写经源码和证据核实的边；代码变化后更新图。
- PR 审查、架构审查或用户明确要求报告 → 按 `skill:html-communication` 默认发布 Postplan draft。公开前检查敏感内容；无法判断时先交安全本地报告，再澄清公开范围。
- 报告必须对应最新 head 的真实命令和日志。定向通过不得概括为全量通过；外部阻塞不得写成代码失败。
- 复用测试前确认它能观察本次预期行为。GitHub 评论 → `skill:leaving-pr-comments`；技术文档与 prose → 先 `skill:engineering-writing` 后 `skill:unslop`；代码任务不加载写作技能。
- 草拟不等于远端写入。未获本任务授权，不提交代码、不创建 PR/Issue。
- 项目 `AGENTS.md` 的明确禁令优先于本技能默认流程，包括交付方式、检查范围和临时产物位置；冲突时执行项目规则并说明覆盖项。
- 代码与文档走 PR-only，不直推默认分支。用户明确要求直接提交且未指明分支时，若当前在默认分支，先说明越界并确认一次。
- `full-stop` / `full-send` → 先读 `playbooks/pr-babysit.md`：前者做到 merge-ready 后交人审；后者在最新 merge gate 通过后负责实际合并。两者都不授权修改其他 Issue/PR/标签、推默认分支、改写共享历史或绕过保护。
- 部署、生产发布、手动关闭 Issue 和删除数据各需单独授权；已授权合并由 `Closes #n` 等关键字自动关闭属于该合并授权。凭据不得写入文件或命令行参数。
- 破坏性或不可逆操作前，列出精确清单并取得用户对该清单的确认。范围包括删除版本受控文件或分支、清空非衍生数据、覆盖生产配置、强推和 `rsync --delete`。可从 Git 或 reflog 恢复不等于获得授权；`git rm`、`git branch -d` 同样受限。含糊的「清理」不构成确认；确认后只执行清单内操作。自产临时产物和构建缓存清理、reflog 抢救性恢复除外，但收尾须列出。

## 质量与完成

- PR 准备前 → 按 `playbooks/pr-open.md` 审查本次功能 diff。清理后重跑受影响测试；L 档隔离审查 → `references/review-protocol.md`，M/L Web 质量门 → `references/web/quality-gates.md`。
- 环 A 交付功能；环 A 完成后出现高代价违规、通用风险或同类问题重复时，才进入 `playbooks/reflect.md` 的工程改进闭环。不要为偶发小错增加永久规则。
- EVALS 不在普通任务中加载。行为、路由、权限或不变量变化时，只读并运行相关 case。
- 明确可执行的目标默认做到全部验收项。阶段进度不等于完成；每阶段后更新 todo 并继续下一项，不询问是否继续。
- 失败先定位根因，修复授权范围内的问题，并继续不依赖阻塞项的工作。外部事件无法唤醒时留下检查点，不承诺会话结束后自动恢复。
- 只在权限边界、必须由用户决定的实质选择、真正外部阻塞或用户要求停止时暂停。自主执行不扩大写入、部署、发布、付费或删除权限。
- 收尾逐项报告已验证、未验证和受阻项目，对应最新工作区状态；核对子代理改动、外部写入和临时产物。
- 默认只委派一层。子代理不得嵌套委派、切换模型或创建编排线程；受限时向上报告。目标扩展到代码、远端或 PR 时，先重判路由、规模、验收和权限。
