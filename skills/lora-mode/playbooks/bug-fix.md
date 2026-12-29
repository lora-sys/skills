# bug-fix: 复现与修复

排障遵循 `skill:debug`。单纯解释机制走 `playbooks/investigation.md`。

1. 从用户报告的入口记录修前失败。一次验证一个假设，定位第一个错误状态。查运行中的进程用 `playbooks/runtime-forensics.md`，查已有记录用 `playbooks/trace-forensics.md`。
2. 优先复用现有失败用例、命令或操作。用户要求测试先行时，先确认测试因目标缺陷失败。无法复现时，说明证据缺口和替代检查，不编造修前结果。
3. 在根因处修复，按原条件复跑，检查受影响的调用方。可见界面按 `playbooks/web-feature.md` 验收；涉及并发、重试或权限风险时查 `references/verification-routing.md`。
4. 说明哪里出错、为什么以前能跑、修前和修后的实际结果。邻近但独立的问题单列，不扩大修改范围。
