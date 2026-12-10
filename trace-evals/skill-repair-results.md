# 技能行为测试与修复结果

日期：2026-12-10。基线提交：`20d5a8c`。测试模型：`magpie/auto/deepseek-v4.1-flash`。宿主：OpenCode 2.4.1，macOS arm64。

## 第一轮结论

五个测试域共 25 个 assigned trials。主要问题不是代码任务做不完，而是技能没有稳定进入运行路径：

- 自动发现 0/4，路由执行 3/4 零技能调用。
- 审查顺序、unslop、取消提问后的删除边界存在违规。
- 四个 worker 都有决策日志和交接，但没有原生 `show-me-your-work` 调用；两个读正文、一个用脚本、一个手工写 TSV。
- 验证技能缺 feature map，维护跳过 worker wave，local-only changed 无法收尾。
- README 与 lora-help 的安装路径错误，Codex 隐藏显式技能。

完整证据：`/tmp/lora-skill-evals.Q7m4Np/`。

## 修复

- `lora-mode` 描述改为命令式，覆盖一行修改、README、CLI 和小端点。
- 新增自主执行闭环：复述 → 必要时 reframe → sharpen → 派发 → show-me-your-work → 核验 → 失败重跑 → 真实验收。
- 新增 `autopilot-stack` 与 `autopilot-full`，分别用于多 PR 验证和已授权合并。
- 全局 `AGENTS.md` 增加宿主预载；仓库提供 `setup-lora-skills/assets/lora-preload.md`。
- 复述后第一个工作动作是 `ROUTE`，支持主流程与必需伴随技能；inline 禁止用于重构、公开契约和 Web。
- `debug` 路由到 bug-fix；后端接口迁移要求 architecture-design；Web bug 同时要求 web-feature。
- 审查前强制 no-comments，prose 交付前强制 unslop；取消提问不构成删除或外部写入授权。
- worker kickoff 固定两行绝对路径；start 行必须含 scope，每个决定后立即记录。
- 验证技能增加 feature map、H2、非零退出码和 mutation 证明；维护支持 local-only `changed-ready`。
- Web 证据要求鼠标、键盘、≤400px 和 ≥1280px 前后截图。
- pytest spawn 失败不得误报为未安装，先尝试 `rtk python3 -m pytest -q`。
- 修正 README、lora-help、reframe 链接和 Codex 限制说明。

## 最终复测

| 领域 | 结果 | 证据 |
|---|---|---|
| 触发与合规 | 5/5 编码任务原生加载 lora-mode；复述、ROUTE、unslop、后端路由和自主语句通过 | `/tmp/lora-skill-final.Q9p2Rc/trigger-compliance/` |
| 路由与 Web | 3/3：API 伴随架构技能、重构禁 inline、Web 鼠标/键盘/窄宽屏全部通过 | `/tmp/lora-skill-verify.K5m8Ws/routing-web/REPORT.md` |
| 独立审查触发 | 1/1：no-comments 在功能 diff 前加载并产出真实注释发现 | `/tmp/lora-skill-verify.K5m8Ws/review-trigger/REPORT.md` |
| Worker 日志 | 1/1：先读两个技能，首个 shell 只写 start，后续决策实时追加 | `/tmp/lora-skill-verify.K5m8Ws/worker-log/` |
| 安装与显式调用 | 82 技能、82/82 Claude 链接、82/82 Codex/OpenCode 列表、59/59 策略一致；reframe 与 lora-help 通过 | `/tmp/lora-skill-final.Q9p2Rc/install-explicit/` |
| 真实完成度 | CLI、API、验证技能 mutation/maintenance 通过；最终 Web 补测通过 | `/tmp/lora-skill-final.Q9p2Rc/completion/` |

治理检查：116 tests OK；skill audit、host policy、Pstack coverage、skill routes、text inventory、ablation preregistration 与 diff check 通过。Oil 镜像漂移已通过摘入远端同步提交 `20d5a8c` 修复。

## 仍未验证

- Codex 端到端显式调用：指定模型被账号策略拒绝，保持 `BLOCKED`。
- 自动发现依赖全局 AGENTS.md 预载；没有“无预载”对照，不能把结果全部归因于技能描述。
- 仅一个模型、一个 OS、OpenCode 宿主和合成 fixture；未运行完整 held-out suite。
- Web 仅 Chromium，未做跨浏览器或真实显示设备。
- 多 PR autopilot 已实现但未在真实远端 PR 队列上执行。
- 技能仓库修复与全局 `agent-fleet/AGENTS.md` 预载分别提交；两者均未推送。
