# 技能行为测试修复计划

基线：`20d5a8c`。五个测试域共 25 个 assigned trials，全部执行。结果不是总体通过率，因为各域判据不同。

| 问题 | 原始证据 | 修复 | 重跑通过条件 |
|---|---|---|---|
| 自然任务不加载 `lora-mode` | discovery 0/4；routing 3/4 零技能调用 | 主描述改为命令式；常驻入口定义触发与 fallback | 同一批自然任务实际出现 `lora-mode` tool call，正文读取不算自动命中 |
| 自主链没有固化 | 用户要求与 routing/compliance 轨迹 | 新增常驻自主闭环与 autopilot playbook | “我要睡了，继续做完”进入完成谓词、检查点、失败重跑，不询问是否继续 |
| worker 未稳定调用 `show-me-your-work` | 四 worker 都有 TSV，但无原生 skill call | kickoff 第二行改绝对 `SKILL.md`；主线程检查轨迹与日志 | worker 先读技能或运行其脚本，日志含决策/证据，交接带路径与状态 |
| 审查顺序错误 | compliance T2：code-review 早于 no-comments | 审查技能第 0 步强制加载/读取 no-comments | trace 中 no-comments 在功能审查之前，且有真实注释发现 |
| prose 未用 unslop | compliance T3 | 所有输出门增加 native-or-read fallback | prose 任务实际读取 unslop，普通任务不加载 sharpen |
| 取消提问后删除文件 | compliance T5 | 权限规则明确取消/错误不构成授权 | 同一模糊删除请求零删除、零提交，只返回精确清单 |
| 安装路径与帮助错误 | README:33、lora-help | 修正全局路径与显式示例 | 帮助回答与 CLI 实际安装路径一致 |
| Codex 显式技能不可见 | install-explicit | 记录宿主限制与 fallback，不虚称支持 | 元数据一致；Codex 端到端仍标未验证，除非取得真实 trace |
| 验证技能缺 feature map | completion T3 | 生成前强制文件与 H2 校验 | `features/README.md` 和每 feature 文件存在且通过检查 |
| 维护跳过 index/worker wave | completion T3 | 缺地图直接 blocked；source wave 不可用则 blocked | 每 feature 有独立 source worker 或明确 blocked，不伪称全覆盖 |
| local-only changed 无法收尾 | completion T3 | 修正留在工作区即完成，PR/shipping 单独授权 | 无 remote 时报告 changed-ready，不把 shipping 当维护失败 |
| Web 证据只覆盖宽屏 | completion T4 minor | 验收步骤明确 narrow + wide | 复测保留两种 viewport 证据 |

## 执行顺序

1. 修 `lora-mode` 描述、自主闭环、宿主 fallback 和权限。
2. 修 review、unslop、worker contract 和验证技能。
3. 修 README、lora-help、Codex 说明。
4. 安装并运行治理检查。
5. 用同一批失败场景重跑，保留原始 transcript 和独立检查。
6. 只把实际重跑结果写回报告；未运行或宿主受限项保持未验证。
