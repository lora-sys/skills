# AGENTS.md

## 从改动处开始

- 改一个技能，先看 `skills/<name>/SKILL.md` 和目标文件。只有改动涉及引用、调用方或共享规则时，才沿相关路径继续查。
- 改一个工具，先看该工具和对应测试。
- `lora-mode` 只在明确点名时启动。

## 权威源

- `lora-sys/skills` 是个人技能的唯一权威源。安装副本和宿主专用技能都不是维护入口。
- `skills/oil-ui/`、`skills/oil-frontend/` 是上游镜像；`skills/oil-ux/`、`skills/oil-motion-effect/` 由 `tools/sync_oil_companions.py` 同步。禁止手动改这些目录。
- 只按当前阶段隐式调用：排错用 `debug`，前端按需选 `oil-ux`、`oil-ui`、`oil-frontend`、`oil-motion-effect`，行为变更后验收用 `functional-verification`，起草工程文档用 `engineering-writing`，仓库文档审稿或定稿用 `doc-guard`。
- 其他技能只在用户点名或已启用的流程、固定步骤要求时读取。加载技能不增加操作权限。用 `tools/check_host_policy.py` 检查宿主元数据。
- 禁止提交凭据、私有部署细节、个人敏感信息、截图和临时产物。

## 安装与同步

- 修改技能后，用 `npx skills add . --skill <name>` 或全局安装命令更新副本。
- Qoder 的 `~/.qoder-cn/skills/` 不受 Skills command-line tool 管理，必须单独同步。
- 安装后运行 `python3 tools/check_skill_drift.py`。已有本仓库技能的目录按全量安装检查。`MISSING` 表示缺装技能，`DRIFT` 表示文件不一致。修复后重跑。
- Magpie 的 `~/.config/magpie/skill-router/` 是本机生成状态。用 `magpie library sync` 更新宿主入口；不要按目录名手工删除未引用快照，等待 Magpie 的回收机制。

## 验证

- 改单个技能，用 `python3 tools/skill_audit.py --skill <name>` 检查入口和引用。只改措辞时核对原意，到此为止。
- 改脚本或执行步骤，跑受影响的用例。优先看技能自己的 `tests/` 或 `package.json`，没有用例就从真实入口复现。改共享契约还要验证受影响的调用方。
- 改路由或权限，用真实场景各核对一次应触发和不应触发的行为。改文风规则，用原句和相近的正常句验证。
- 只为现有检查漏掉的具体行为错误补最小用例，放在相关代码的测试里。一次性验证用完即清。除非用户明确要求，不建回归框架、题库、评分器、验收技能、报告流水线或额外 CI。
- 提交前运行 [README 的全仓检查](README.md#参与贡献)，包括 `python3 tools/skill_audit.py`。失败就修，不放宽阈值或跳过检查。

## 提交

- 文档保持简洁、直接，定稿前运行 `doc-guard` 和 `unslop`。
- `tools/doc-guard-baseline.json` 只豁免未改动行的既有文档错误。改动行和工具故障不能豁免。
- 使用 Conventional Commits，例如 `feat(<skill>): add ...` 或 `fix(<skill>): correct ...`。
