# pr-open: 准备并创建 Pull Request

> **适用**：本地 PR 草稿、创建 PR、更新正文，或由 `full-stop` / `full-send` 进入 PR 流程。

## 步骤

只要草稿时，读取可用证据并执行步骤 4–6，不改代码、不推送、不创建 PR。仅改已有正文时走下方精简路径。

审查前必须先加载并执行 `skill:no-comments`，再继续功能审查或修复。

1. **准备上下文。** 当前任务链尚未加载或会话恢复时读取 `references/change-impact.md` 和 `references/pr-review-policy.md`；否则复用。查看目标分支、merge-base、head、未提交改动和该分支是否已有 PR；保持用户已有工作。Full mode 若当前在默认分支，为本任务创建 topic branch，不推默认分支。只接续 head 与当前任务分支匹配的已有 PR；分支不匹配就停止，不修改该 PR。Full-stop 授权仅对这条任务 PR 关闭 auto-merge / 退出 merge queue；改动前和每次 push 前核实已关闭，不能确认时暂停。Full-send 接手已有 PR 时按 `playbooks/pr-babysit.md` 步骤 1 检查 queue / auto-merge：Agent 额外核验的条件满足、且所有未完成 gate 都有已核实的仓库规则保护时，才可保留并等待；否则先清除排队/自动合并再等待或写入。
2. **执行功能 diff 中的局部清理。** 按 `references/dead-code-prevention.md` 规则 1–6 处理本次 diff、直接调用点、关联配置、资源引用、测试和文档，不扩大为全仓审计。静态工具和未引用报告只产生候选，删除前完成规则 2 的引用与运行路径核验并记录候选证据；同一 PR 内完成规则 3 的替换删除，无法立即删除的临时代码按规则 6 标注。文档按规则 5 与 `references/document-authority.md` 更新权威版本。遵守 `references/authorization.md` 的删除边界，不自动删除公开契约、数据迁移、兼容路径和动态加载代码。若 PR 的目标是代码库清理，按 `playbooks/code-cleanup.md` 对请求范围执行审计，全仓审计不替代本步骤。
3. **完成局部清理并复验。** 合并前（声明 ready、请求合并及执行合并前）必须满足 `references/dead-code-prevention.md` 规则 1 的完成定义，这项要求属于每个 PR，不推迟到项目结束或独立清理任务。局部清理后运行覆盖受影响行为的相关检查并核对当前 head；改动测试按规则 4 运行 `python3 tools/check_test_quality.py <相关路径>`，临时代码按规则 6 运行 `python3 tools/check_temporary_code.py <相关路径>`，项目有等价检查时用项目命令并注明。将命令、实际输出、例外原因和未覆盖项写入 Evidence。清理改变对外行为时撤回该项，或按新任务重新界定范围；不得把行为变更当作清理结果。
4. **核对范围与风险。** 一个 PR 仅聚焦一个逻辑变更。依据实际 diff 与受影响模块评定 Low / Medium / High 风险并陈述理由；作者身份不降低风险等级。仅有改动摘要而无实际 diff 时，风险与可逆性必须标注为 `未评估` 并说明缺少证据，严禁仅凭模块名或主题推测等级。遵循仓库惯例拟定标题，直接陈述解决的问题或收益。不用文件清单代替行为说明。
5. **说明动机和行为。** 依 `skill:engineering-writing` 加载 `skill:why` 和 `skill:how` 的写作模式。先用一两句说清谁遇到了什么问题、为什么值得改，再用同一个例子对照改动前后的结果。按 `references/change-impact.md` 核实影响范围和未知项。
6. **撰写 PR 描述。** 按下方格式起草，目标不超过 40 行。长证据和日志用链接。按 `skill:unslop` 检查，保存正文后运行 `skill:doc-guard` 并清除阻断项。只要草稿就交付完整 Markdown。需附验证媒体时按 `playbooks/file-pr.md` 排版，只用 `skill:file-upload` 本次实际返回的链接。缺少 R2 凭据时严禁向用户索取令牌。
7. **独立审查。** 仅在准备提交或更新真实 PR、或用户明确要求独立审查时，启动一次 Spec / Standards 独立审查；审查须同时核对 Issue / 验收条件、base 到 head 的 diff、验证结果与正文中的影响说明。若用户仅要求本地 PR 草稿且无代码修改或远端写入，不另派 reviewer/subagent，完成证据与格式自查并标出未决项即可。High 风险真实 PR 须额外增加一次聚焦安全、数据、并发或恢复路径的独立审查，并遵循 `references/pr-review-policy.md` 的人工审批门禁。缺乏 Spec 时如实注明并继续 Standards 审查，不得擅自执行缺失的 setup 命令。仅修复 blocker 与 should-fix。若真实 PR 流程无 reviewer，由当前 Agent 执行同等核查并注明未独立复核。显式 PR review 请求继续走 `playbooks/pr-review.md` 双轴审查。
8. **创建并核验。** 创建或更新 PR 前确认 `references/dead-code-prevention.md` 规则 1 的局部清理完成项已记录且对应当前 head。创建前必须将 Evidence 对齐至当前 head 及最新真实执行命令与日志；存在具体验证性质时，明确记录性质名称、覆盖源码、工具版本、命令、结果、假设边界及未覆盖项。确认验证覆盖映射对应当前 head；覆盖代码若已变更，先走维护流程再报告结果。已修复的早期失败须更新为最新通过结果，未复跑项标为未复验。普通开 PR 请求在披露外部阻塞后可创建 PR，但不得声明 ready 或任务收尾；用户要求 full-stop/full-send 时依 `playbooks/pr-babysit.md` 等待至 ready 或确认阻塞。读取 GitHub checks/status，严格区分失败、运行中与无记录。读回远端标题、正文、最新 SHA 和状态，核对行为说明与验证结果是否对应当前 head。交付前清点本任务创建的临时文件、日志、验证目录与工作树，逐项标为已清理、为审查保留（注明路径与用途）或未确认；仅清理由本任务创建且确认无用的产物，严禁用干净的 `git status` 代替清理核查。

**轮次预算**：普通 PR 设一轮初始 review，以及最多两轮针对实质问题的 fix → push → recheck；该预算与 `playbooks/pr-babysit.md` 共用。若安全、认证、数据丢失或并发风险仍有 blocker / should-fix，最多允许五轮。后续轮次仅复查行为变更与未解决项；纯文档、正文描述、附件或格式调整不重跑代码测试，亦不触发新一轮 review。达到上限即交付当前已验证状态与阻塞清单；未通过的必需门禁必须明确标为阻塞，严禁将「已创建 PR」等同于「问题已解决」。

## 仅更新已有正文

先读取最新正文、base/head 和 diff。按步骤 5–6 核实并改写指定段落，保留其他准确内容。只更新证据时不用重写动机。用户授权远端更新后才保存，再读回正文确认对应最新 head。此路径不创建分支或 PR、不提交代码、不做代码审查，不运行无关测试。涉及 CI 或审查跟进时移交 `playbooks/pr-babysit.md`。清理本次生成且确认无用的临时文件。

High 风险审查若进行到第三轮仍未收敛，须重新评估设计方案与问题根因；仅当后续轮次能验证实质性修复时，方可使用至多五轮预算。严禁重复提交缺乏新证据的既有 finding。

## 描述最小格式

```markdown
## Why
<谁遇到了什么问题，为什么要改？>

## How
<相同输入下，原来会怎样，现在会怎样？哪一步改变了结果，谁会受影响？>

## Evidence
Base: `<sha>` · Head: `<sha>` · Coverage: <证据范围与未验证项>
`<实际命令>` → <观察到的结果；行为变化时补充前后差异>

## Risk and recovery
Tier: <Low | Medium | High | 未评估> · Reason: <依据 diff 的一句话；无法评估时说明缺少的证据>
Reversibility: <easy to reverse | hard to reverse | 未评估> · Blast radius: <受影响模块或用户；无法评估时说明未知范围>
Rollback: <feature flag, revert, or recovery steps; state when reverting this PR is sufficient>
```

普通 PR 不为内部 pre-open 审查另行编写 Postplan。仅在用户明确要求独立报告，或任务符合 `references/postplan-reports.md` 的报告型场景时，方可生成 Postplan。

## 移交

用户明确要求跟进 CI 或审查评论时，移交至 `playbooks/pr-babysit.md`。
