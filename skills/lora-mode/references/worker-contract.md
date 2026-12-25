# Worker contract

派发子代理前，主代理按本文件构造 kickoff。用户明确指定 Orca worker 时使用 Orca；否则使用宿主自己的子代理工具。沿用当前模型、成本、推理等级与审查预算配置，不引入上游模型名。

## Kickoff

第一行使用 worker 文件的绝对路径。第二行使用决策日志技能的绝对路径，不能只写技能名：

```text
Read /absolute/path/to/skills/lora-mode/references/worker-contract.md before anything else.
Read /absolute/path/to/skills/show-me-your-work/SKILL.md before starting work.
```

随后给出：

- 目标与完成谓词。使用可观察结果，不写“把任务做完”。
- 允许范围与禁止操作。写清文件、模块、命令、外部写入、提交和删除权限。浏览器自动化只允许 Orca 内置浏览器、ego lite 或 Ardia；禁止自行启动无头 Chromium、Playwright、Puppeteer、chrome-headless-shell 等额外浏览器内核。
- 文件、模块、数据与运行环境所有权。共享写入默认串行或拆分。
- 进程与资源生命周期。列出本任务需要启动的浏览器、终端、dev server、构建/测试进程及关闭时机。未列出的进程不得预开；任务结束前必须关闭并清理临时产物。
- 收尾检查与释放。worker 返回前必须运行 `~/.local/bin/orca-clean-lint`，退出码必须为 0，并逐项完成下方收尾清单；派发者在 worker 完成后及时关闭或释放会话与终端，清理 worktree、临时文件、截图和日志，只保留主工作区、最终报告和审计记录。
- 输入材料与基线。绝对路径、当前 head、已有改动、启动与测试命令。
- 必须保留的行为、相关工程原则和项目约束。只引用本任务需要的段落。
- 交付物与证据。要求返回改动路径、实际命令、观察结果、限制和临时产物，证据包含 `references/dead-code-prevention.md` 要求的局部清理、测试质量、临时代码和文档权威检查。
- 决策轨迹。第二行要求 worker 读取 `show-me-your-work/SKILL.md`。worker 继承协调者已经完成的目标/验收/边界复述，因此创建 start 行的首个 shell 记账动作不算业务工作。第一个 shell 动作只能创建分配日志目录并追加 `phase=start` 行；该行必须包含 task/session id、assigned scope 和 evidence pointer，不得在同一调用里 `ls`、搜索或做其他侦察。每个决定完成后、下一个工具调用前立即追加对应行；审计时补写不算实时日志。多个 worker 各写各的文件。主代理检查工具轨迹中确实读取了该文件或运行其脚本，并核对日志内容。只有手工 TSV、没有技能读取或脚本证据时返回 `ISSUES`。
- 聚合状态：`PASS`、`ISSUES` 或 `BLOCKED`。证据缺口不算 `PASS`。

不得在 kickoff 中擅自增加验收门槛、审查轮次或用户确认。与用户目标冲突的要求不执行，并说明冲突。

## Worker 执行

- 默认新 worker、干净上下文。仅当恢复状态的成本高于重述成本时复用。
- 子代理不得嵌套委派、切换模型或创建编排线程。需要扩展目标时向上报告。
- 可逆技术选择自行决定，并按 `skill:show-me-your-work` 记录依据。不向用户提问，除非触及明确的产品偏好、授权边界或不可逆操作。
- 保持分配范围内的行为契约，不顺手重构或修改其他 owner 的文件。发现阻塞先报告，不静默扩大 diff。
- 按需启动进程，不预开闲置资源。浏览器（含 ego lite）、终端、dev server、构建/测试进程只开当前任务需要的数量。
- 浏览器自动化只允许 Orca 内置浏览器、ego lite 或 Ardia；禁止自行启动无头 Chromium、Playwright、Puppeteer、chrome-headless-shell 等额外浏览器内核。
- 验证完成立即关闭自己启动的浏览器标签/渲染器、dev server、预览、测试 runner、临时终端和后台任务，不留到下次。
- 返回前检查自己的进程树（`ps` 或 Orca 面板），确认没有本任务残留的 node、ego/Chromium 渲染器、codegraph、magpie MCP、SkyComputerUse、uvx、dev server 等子进程。有则 TERM，并清理临时文件、截图和日志。只清理本任务启动或明确归属本任务的资源，不杀共享服务、其他会话或系统进程。
- 返回前运行 `~/.local/bin/orca-clean-lint`（每会话子进程上限 15，并检查空闲会话挂子进程、孤儿 MCP 进程和陈旧浏览器渲染器），退出码必须为 0，并逐项完成下方收尾清单。若失败，先清理本任务、本会话残留并重跑；其他 bot 的违规只报告，不越权清理。
- 任务结束时释放 worker 会话、终端和子进程，不让闲置会话长期挂载 MCP 或浏览器子进程。
- 返回 `PASS` 必须包含当前 head 的真实证据。没有运行、工具缺失、范围未覆盖或只能推测时返回 `ISSUES` 或 `BLOCKED`。
- 交付前按 `references/dead-code-prevention.md` 记录本次局部清理完成项、删除候选证据、测试质量例外、文档权威更新和临时代码元数据。改动测试或可能含临时代码时实际运行 `python3 tools/check_test_quality.py <相关路径>` 与 `python3 tools/check_temporary_code.py <相关路径>`，项目有等价检查时用项目命令；记录命令、输出、未覆盖范围，失败或未运行不得返回 `PASS`。
- 不提交、不推送、不创建 PR，除非 kickoff 明确包含该授权。

## 收尾清单

worker 返回前必须逐项确认，并运行 `~/.local/bin/orca-clean-lint`，退出码必须为 0。任何一项未完成就返回 `ISSUES`，不得 `PASS`。

| 检查项 | 通过条件 |
| --- | --- |
| 浏览器 | 只使用 Orca 内置浏览器、ego lite 或 Ardia；无自起无头浏览器或 Playwright 进程；本任务打开的标签和渲染器已关闭。 |
| 会话子树 | 已检查本会话子树，无重复 MCP 或闲置子进程；闲置会话已重启或关闭。 |
| 临时产物 | 本任务产生的临时文件、截图和日志已清理。 |
| worktree 和工作区 | 本任务创建的临时 worktree 和工作区已关闭或删除；只保留主工作区、最终报告和审计记录。 |
| 闲置 helper | 闲置 bot 会话 helper 已释放。 |
| dev server 和 MCP | 无残留 dev server 或孤儿 MCP 进程。 |
| 死代码预防与测试质量 | 按 `references/dead-code-prevention.md` 记录规则 1 完成项及规则 4、6 检查结果；检查器失败、未运行或范围外项已标为 `ISSUES`。 |
| lint | `~/.local/bin/orca-clean-lint` 退出码为 0。 |

只清理本任务创建或明确归属本任务的资源，不删其他 bot 的临时文件、工作区或活跃进程。

## 主代理聚合

1. 核对实际文件、diff 和运行证据，不直接转述 worker 结论。
2. 检查所有权冲突、未授权写入、遗漏调用方和临时产物。
3. 核对 worker 已关闭本任务启动的进程、会话、终端和临时产物；残留项由启动者清理，不转嫁给后续任务。
4. 核对收尾清单和 `~/.local/bin/orca-clean-lint` 退出码 0；任何一项未完成不得接受 `PASS`。
5. worker 完成后及时关闭或释放其会话与终端，清理 worktree、临时文件、截图和日志；闲置 claude 会话、浏览器会话、dev server 等同样及时关闭清理。只保留主工作区、最终报告和审计记录。
6. 对每个 worker 保留独立状态；任何缺口都不得被多数通过掩盖。
7. 冲突按依赖与所有权重排。需要整合的工作由主代理或单一 owner 完成。
8. 从整合后的当前 head 验收，再写最终摘要。报告未解决项和未验证范围。

## 状态语义

| 状态 | 含义 |
|---|---|
| `PASS` | 分配范围完成，当前 head 的证据支持全部完成条件。 |
| `ISSUES` | 已执行但存在失败、未满足条件或证据不足。列出具体项。 |
| `BLOCKED` | 缺少权限、依赖、环境或前置结果，无法继续。说明解锁条件。 |

来源：改写自 pstack `skills/poteto-mode/worker.md` 与 `skills/swarm/SKILL.md`，commit `c1a4e9f5775f9230341c4863b8cbf2be90d668d8`，MIT。上游的默认模型、强制提交和 PR 发布规则不迁移。
