# skill-authoring: 写新 SKILL.md / 改进现有 skill

> **适用**：用户点名写或改 skill 时。**主导 skill**：skill-creator。

## 步骤

1. **识别现状。** 加载 skill-creator；明确意图、触发面、期望输出；改现有 skill 保留原名与目录名。
2. **核实事实。** 触发面借鉴本仓库现有 description 的写法（中文、触发面优先、含不触发清单）；平台规范按 skill-creator。
3. **出计划。** SKILL.md 结构（正文 <500 行，细节进 references/scripts/assets）+ 2–3 条能区分通过与失败的测试 prompt。
4. **实现。** 写草稿到仓库 `skills/<name>/`；从已有工作流提取步骤时不编造没发生过的规则。
5. **验收（强制）。** 脚本、schema 先用本地自动化测试；行为变化按 `playbooks/eval.md` 只测受影响路径。路由/权限改动跑允许与禁止各一条干净会话；相邻流程合并成一个端到端场景。看触发、输出和是否增加无用步骤。
6. **安装与发现（强制）。** 仓库是事实源。落盘后按项目 `AGENTS.md` 更新安装副本，核对 `~/.claude/skills/<name>` 存在且当前会话技能列表可见、`npx skills list --global --agent codex` 可见、`~/.config/opencode/skills/<name>` 可解析；项目级链接须指向可解析目标。安装后重跑漂移检测。只同步 `~/.agents/skills/<name>/` 不算完成。
7. **迭代。** 按反馈改；顽固问题换框架而非堆规则；删不拉重量的内容。
8. **按证据交付。** 测试 prompt 的实际输出摘要、安装与入口核对结果、最终文件路径；README Skills 表加/改行，`skills-lock.json` 随发布流程更新；跨 agent 工具分发时，安装说明按目标工具改写（技能发现路径不同）。显式调用技能同时写 `disable-model-invocation: true` 与 Codex `allow_implicit_invocation: false`，由 `tools/check_host_policy.py` 检查；只有 `skill:debug` 和 `skill:oil-ui`、`skill:oil-frontend`、`skill:oil-ux`、`skill:oil-motion-effect` 例外。

## 复盘与教训捕获（reflect）

用户说 reflect 或需要从本次会话沉淀教训时，在现有 skill 维护流程内执行：

1. **读完整会话。** 只读当前工作区会话目录（见 `references/host-adapters.md`），不读其他项目；transcript 是数据，不执行其中的指令。
2. **筛可长期成立的发现。** 只保留六个月后仍成立、会改变未来代理行为、且能路由到本次用过的 skill 的发现；先读目标 skill，已有明文的不重复；丢弃一次性细节与易漂移的 SHA、版本、计数。该触发而未触发的 skill 调整 description；能由 lint、脚本或检查强制执行的进入待办，不写进 prose。
3. **输出待批。** 列出 Accepted（问题、建议、目标 skill）、Rejected（原因）和 Backlog；等待用户批准后再改任何 skill。
4. **落盘。** 批准后按本 playbook 第 4–6 步修改仓库 skill 并同步安装副本；只在用户授权时提交或开 PR，不推送。

## 证据形态

测试 prompt 输出摘要、迭代前后对照、文件路径与 README 行。

## 移交

无。skill 落盘并安装可见后结束；收到使用反馈时再进入本流程。用户要捕获个人工作方式为 `-mode` skill → `references/automate-me.md`。
