# AGENTS.md

本文件是仓库的常驻契约，只记录本仓库特有、违反代价高且无法由代码或工具直接得出的事实。通用任务流程、权限和验证规则由 lora-mode 承担（权限正文见 `skills/lora-mode/references/authorization.md`）。项目禁令优先于技能默认流程；可机械检查的规则由 `tools/` 与 CI 执行，正文只保留规则或命令指针。

## 不可违反的事实

- `lora-sys/skills` 是唯一权威源；不得把安装副本当作权威源，也不得只在安装副本上维护改动。
- `skills/oil-frontend/` 与 `skills/oil-ui/` 是上游镜像；`skills/oil-ux/` 与 `skills/oil-motion-effect/` 由 `tools/sync_oil_companions.py` 从 oil-ui 同步并叠加 Lora 集成说明。这些目录禁止手动修改，本地改动会被 `.github/workflows/sync-oil.yml` 覆盖。
- 禁止提交凭据、私有部署链接、个人敏感信息、测试截图或临时导出产物；缓存与构建产物由 `tools/skill_audit.py` 拒绝。
- 测试或审计失败必须修复代码或策略；不得放宽阈值、跳过失败，或把未运行的检查写成通过。
- 提交前必须通过 `README.md` 的提交前检查全部命令。

## 事实来源与安装

- 仓库修改完成后，必须用 `npx skills add . --skill <name>` 更新项目级副本，或用 `npx skills add lora-sys/skills --skill <name> --global` 更新全局副本。
- 安装完成的判定（缺一不可）：
  - `~/.claude/skills/<name>/SKILL.md` 可读，且 Claude Code 技能列表可见该技能。
  - `npx skills list --global --agent codex` 能列出该技能。
  - `~/.config/opencode/skills/<name>/SKILL.md` 可解析；该目录整体链接到 `~/.agents/skills`。
  - 项目级 `.claude/skills/<name>` 存在时，必须能解析并与仓库一致。
- Qoder 的 `~/.qoder-cn/skills/` 不受 skills CLI 管理；该目录存在副本时，必须手动与仓库同步，并纳入漂移检查。
- 项目级链接必须指向可解析目标。优先指向 `~/.agents/skills/<name>`；使用相对链接时，必须用 `cat <link>/SKILL.md >/dev/null` 验证。`.claude/` 已被忽略，不得提交链接。
- `npx skills add ... --global` 可能用远端版本覆盖共享副本；安装后必须运行 `python3 tools/check_skill_drift.py`。有 `DRIFT` 输出时，必须用仓库整目录覆盖对应副本，并重新核对全部入口。
- 外部会话修改过安装副本时，必须先与仓库逐文件对照（`diff -u`），确认差异方向后回写并提交；不得让安装副本成为唯一改动点。

## 目录与验证

- 技能入口必须是 `skills/<name>/SKILL.md`，frontmatter 必须通过 `python3 tools/skill_audit.py`；新增或修改后必须通过 README 的提交前检查。
- `lora-mode` 的路由、权限或行为规则变化时，必须按 `trace-evals/test-plan.md` 运行相关 case；禁止修改 held-out 题目。

## 写作与提交

- 英文技术文档、PR/Issue 和审查意见必须通过 `engineering-writing` 的检查；中文文档必须遵循同等简明、直接原则；所有 prose 定稿前必须用 `unslop` 清除套话。
- 提交信息必须使用 Conventional Commits，例如 `feat(<skill>): add ...`、`fix(<skill>): correct ...`。
