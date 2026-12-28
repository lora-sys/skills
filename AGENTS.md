# AGENTS.md

本文件只记录仓库特有的高风险约束。通用流程、权限和验证规则由 `lora-mode` 承担。

## 权威源

- `lora-sys/skills` 是个人技能的唯一权威源。安装副本和宿主专用技能都不是维护入口。
- `skills/oil-ui/`、`skills/oil-frontend/` 是上游镜像；`skills/oil-ux/`、`skills/oil-motion-effect/` 由 `tools/sync_oil_companions.py` 同步。禁止手动改这些目录。
- 只有 `debug` 与 `oil-ui`、`oil-frontend`、`oil-ux`、`oil-motion-effect` 保留隐式调用；其余技能必须显式调用，宿主元数据由 `tools/check_host_policy.py` 检查。
- 禁止提交凭据、私有部署细节、个人敏感信息、截图和临时产物。

## 安装与同步

- 修改技能后，用 `npx skills add . --skill <name>` 或全局安装命令更新副本。
- Qoder 的 `~/.qoder-cn/skills/` 不受 Skills command-line tool 管理，必须单独同步。
- 安装后运行 `python3 tools/check_skill_drift.py`。出现 `DRIFT` 时，先对照仓库修复副本，再继续验证。
- Magpie 的 `~/.config/magpie/skill-router/` 是本机生成状态。用 `magpie library sync` 更新宿主入口；不要按目录名手工删除未引用快照，等待 Magpie 的回收机制。

## 验证

- 技能入口必须是 `skills/<name>/SKILL.md`，并通过 `python3 tools/skill_audit.py`。
- 修改 `lora-mode` 的路由、权限或行为时，按 `trace-evals/test-plan.md` 运行相关 case，不修改 held-out 题目。
- 提交前运行 README 的检查命令；失败就修，不放宽阈值或跳过检查。

## 提交

- 文档保持简洁、直接，定稿前运行 `doc-guard` 和 `unslop`。
- `trace-evals/doc-guard-baseline.json` 只豁免未改动行的既有 doc-guard error；改动行上的 finding 永不被基线豁免。
- 使用 Conventional Commits，例如 `feat(<skill>): add ...` 或 `fix(<skill>): correct ...`。
