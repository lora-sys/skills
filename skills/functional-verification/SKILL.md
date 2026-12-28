---
name: functional-verification
description: 从真实用户入口验收 Web、桌面、命令行工具、API、后台任务及集成，或生成、维护项目级可复跑验收技能。
disable-model-invocation: true
---

# functional-verification

从真实使用者入口验证功能。可单次使用，也可为重复验收生成并维护项目级验证技能。静态检查只能证明各自覆盖的性质，不能替代真实操作。

## Skill repository map

Before changing a packaged skill, run `python3 tools/skill_test_map.py --from-skill <name>`. Run the listed local tests, owned suites, and consumer suites after the change. Use `--from-test <path>` to trace a failing test back to its owner. Add new suites to the skill's `evals/manifest.json` and regenerate the map with `python3 tools/skill_test_map.py --write`.

## 单次验收

1. 选择用户实际入口：Web、桌面、命令行工具、TUI、API、移动端、SDK 或后台任务。记录环境、版本、启动命令、初始状态、输入、预期结果和隔离数据。
2. 启动并确认实例。核对进程、端口、版本和数据环境，避免操作旧进程或生产数据。
3. 驱动正常路径。命令行工具检查退出码、stdout/stderr 和文件；API 检查响应、状态变化和持久化；UI 操作真实页面并观察结果；后台任务检查下游产物。
4. 驱动相关失败和边界路径。检查错误反馈、状态是否诚实、重试是否产生重复副作用。
5. 记录证据和限制。保留实际操作、关键输出、截图或日志。任何断言失败、必需证据缺失或真实入口不可运行时，验收命令必须返回非零退出码；不得打印 `FAIL` 后退出 0。命令启动失败不等于工具未安装：先检查退出码与 stderr，再尝试模块形式。例如 `rtk pytest` 找不到二进制时，使用 `rtk python3 -m pytest -q`；不得仅凭 spawn 错误声称环境缺少 pytest。无法运行真实入口时标为未验证或受阻，不用单测冒充。

## 生成项目级验收技能

当同一应用需要反复验收时，读取目标项目的启动脚本、配置、现有测试和功能清单，再与用户确认未知项。在项目内生成 `verify-<app>` 技能，只写可执行且改变验收行为的内容：

- Launch：启动命令、配置、依赖和可用状态判断。
- Doctor：健康状态、版本、运行实例和端口检查。
- Drive：真实用户操作或程序调用，含输入、前置状态和清理。
- Evidence：输出、退出码、截图、日志、持久化状态及保存位置。
- Cleanup：只清理本次创建的进程、数据和临时目录。
- Feature Map：功能到入口、驱动步骤和证据的映射。

在隔离副本运行生成技能，至少正常与一个失败路径都要能操作真实入口并给出判定。不能运行的检查标为 blocked，不伪造通过。

## 维护

项目代码、入口或验收环境变化后，复跑原功能地图。将结果分为 clean、changed、blocked：clean 表示行为与断言仍匹配；changed 表示需要更新步骤或断言；blocked 表示缺少环境或权限。只有产品行为确实变化时才改断言，并说明依据。不得为了绿灯弱化检查。

重复使用的命令应进入项目现有测试或脚本入口，不新建重复框架。
