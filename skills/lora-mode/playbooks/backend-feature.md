# backend-feature: 后端服务、API、脚本与工具

> **适用**：后端服务、API、CLI 脚本、数据处理工具、爬虫类开发。**主导 skill**：无专门 skill，按本 playbook 执行并遵循 `skill:debug` 纪律。代码库治理标准见 `references/codebase-governance.md`。

## 步骤

1. **识别现状。** 运行方式（本地/部署）、语言与依赖管理、现有入口、配置与凭据来源、输出消费方。改动移除或重塑公开接口、跨多个模块，或需要选择迁移顺序时，先读取 `skill:architecture-design` 或 `../../architecture-design/SKILL.md`，再进入实现。
2. **核实技术事实。** 库与运行时版本查官方文档；CLI 参数用 `--help` 验证，不凭记忆。
3. **确定改动范围。** 说明预期行为、方案、涉及的模块、风险、待决事项和验收方法。核对数据归属、状态变化、输入、输出、退出码和错误路径。有并发、重试、权限等具体风险时读 `references/verification-routing.md`。通用问题先按 `playbooks/investigation.md` 找成熟方案。
4. **实现最小正确变更。** 数据形状先行；用判别联合、状态机或注册表表达领域，避免散落布尔值和重复形状假设。外部输入在边界解析结构与约束，内部信任已验证数据。命令重试或崩溃恢复必须幂等或可恢复。显式处理错误，不吞异常；机密只从环境读取；改动收敛在模块内部。
5. **验证行为。** 复用项目已有检查。按 `skill:functional-verification` 从命令行、API 或实际调用方运行受影响的操作，核对下游结果和相关失败路径。新工具给出可复现的命令和实际输出。
6. **按风险审查。** 核对输入边界、错误处理和调用方看到的结果，删去重复实现和无效测试。需要独立审查时按 `references/review-protocol.md` 执行。进入 PR 时复用 `playbooks/pr-open.md` 的审查。
7. **交付。** 说明运行结果、适用范围和未验证的路径。

## 移交

需要 Web 界面配套 → `playbooks/web-feature.md`；需要上线 → 与用户确认部署方式后走对应发布流程（本 playbook 不含部署）。
