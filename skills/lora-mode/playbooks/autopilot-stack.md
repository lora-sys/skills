# autopilot-stack: 多 PR 自主验证，不合并

适用：用户要求持续完成多个相互依赖的 PR，或明确说“自主跑完”。默认停在 verified，不授予合并、推送默认分支、部署或发布权限。

1. **定退出谓词。** 列出全部 PR、依赖顺序、每个 PR 的验收条件和最终 verified 状态。用户只给目标时，先从仓库与任务材料推导，不停下来问是否继续。
2. **先 reframe 再 sharpen。** 模糊任务先读 `../../reframe/SKILL.md`，定问题与证据；再读 `../../sharpen/SKILL.md`，写成独立 worker 指令。简单明确任务可跳过，并在决策日志说明原因。
3. **每个 PR 一个 owner。** 按 `references/worker-contract.md` 派发，kickoff 前两行分别是 worker-contract 与 show-me-your-work 的绝对路径。owner 在自己的 worktree 或隔离目录实现、验证并记录决策。
4. **尽早开 PR。** 仅在用户已授权创建 PR 时执行；否则保留本地分支与验证结果，报告外部写入受阻。注释审查与功能审查都按各 playbook 执行。
5. **按依赖整合。** stack 只有真实代码依赖时才叠放，否则从 trunk 独立展开。下层 PR 产生新 head 时，上层重新验证受影响行为。
6. **独立核验。** 主线程从整合后的当前 head 检查 diff、worker 决策日志、真实入口证据和 CI。任何缺口都标 `ISSUES`，不得用 owner 自述替代。
7. **失败重跑。** 修复后用原失败场景复测。通过后才进入下一 PR；平台期换方法，不放宽完成谓词。
8. **停在 verified。** 全部 PR 在当前 head 验证通过后交付列表、证据和未决项。没有用户明确 go，不合并、不推默认分支、不部署。

## 证据形态

PR/分支状态、依赖图、每 owner 的决策日志、当前 head 的真实入口证据、失败重跑记录、`PASS` / `ISSUES` / `BLOCKED` 汇总。

来源：改写自 pstack 的 autopilot-stack 与 autopilot-full playbooks，commit `c1a4e9f5775f9230341c4863b8cbf2be90d668d8`，MIT；不迁移 Cursor cloud agent 或默认模型。
