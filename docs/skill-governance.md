---
doc_type: markdown
id: DOC-SKILL-GOVERNANCE
owner: lora-sys
status: active
---

# 维护技能仓库

安装见 [README](../README.md)。维护源文件、同步副本和提交前检查见 [AGENTS.md](../AGENTS.md)。

## 按问题查

| 问题 | 入口 |
|---|---|
| 为什么本机和仓库的行为不同？ | 先用 `python3 tools/check_skill_drift.py` 比较副本，再用 `python3 tools/check_host_policy.py` 检查调用策略。 |
| 为什么技能没有被选中？ | `python3 tools/check_skill_routes.py` 只认入口栏开头、`→` 后或独占一行的 `skill:名称`。实际选了哪个技能，看这次请求的工具记录。 |
| 文件为什么超限？ | [审计策略](../tools/audit-policy.json) 定义行数和字节上限。`skill_audit.py` 执行检查。 |
| Agent 多读了哪些文件？ | 对照这次任务的工具记录，区分宿主预载、主动读取和实际执行。 |
| CI 跑了哪些检查？ | [仓库检查](../.github/workflows/skill-governance.yml) 和[文档检查](../.github/workflows/doc-guard.yml) 定义完整步骤。 |
| Pstack 的某个技能迁到哪里了？ | [来源与本地入口](pstack-skill-coverage.md) |
