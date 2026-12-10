# autopilot-full: 已授权合并的多 PR 自主执行

适用：用户明确授权完成并合并指定 PR 队列。只有合并授权覆盖的 PR 才能进入本流程；其他 PR 停在 merge-ready。没有合并授权时使用 `playbooks/autopilot-stack.md`。

1. **先确认授权边界。** 列出队列中的 PR、允许的合并范围、禁止操作和完成谓词。计划陈述不是 go；含糊“处理一下”不授权合并。
2. **先 reframe 再 sharpen。** 模糊任务先读 `../../reframe/SKILL.md`，再读 `../../sharpen/SKILL.md`，把每个 PR 写成有独立验收的 worker 任务。
3. **每个 PR 一个 owner。** 按 `references/worker-contract.md` 派发。kickoff 前两行是 worker-contract 与 show-me-your-work 的绝对路径。owner 建分支、实现、开 PR、跑真实验收并记录决策。
4. **注释与功能审查。** 代码就绪前先运行 `skill:no-comments`，再按 `playbooks/pr-open.md` 做功能审查。独立验证从最终 head 取证。
5. **当前 head 门。** 每个新 head 重新跑相关 CI 和真实入口。只有绿色 CI 不足；必须有独立验证和仓库要求的批准。
6. **主线程根层核验。** 检查 owner 的决策日志、diff、CI、真实证据和外部写入。任何放宽门禁、allowlist 或预算的动作都需要独立证据，不能被 owner 自批。
7. **合并。** 仅在授权范围内、当前 head 全部 gate 通过后合并。冲突只处理本任务自有分支；不改保护规则，不推默认分支，不绕过批准。
8. **循环审计。** 宿主提供 `/loop` 或事件能力时，按 `references/host-adapters.md` 设置检查点与停止条件；没有能力时持续当前可执行部分，并明确会话结束后无法自动恢复。
9. **停止与收尾。** 用户说停时立即向 owner 传播零写入并取消 watcher。全部合并后按 `playbooks/post-merge-cleanup.md` 清理，用 `skill:unslop` 定稿。

## 证据形态

授权范围、PR 当前 head、owner 决策日志、独立验证、CI、合并记录、停止条件和最终状态。

来源：改写自 pstack `playbooks/autopilot-full.md`，commit `c1a4e9f5775f9230341c4863b8cbf2be90d668d8`，MIT；保留 Lora 权限、模型与审查预算。
