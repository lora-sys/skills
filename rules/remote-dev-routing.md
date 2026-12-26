# 远程开发任务路由规则

## 目标

降低本机 Mac 的开发负载。开发任务由负责该任务的 bot 自行选择执行环境，不为分发而分发。远程主节点优先承接较重任务，轻量和中等节点按任务特性分担。

## 环境

实际环境 selector 和主机名等标识，连同 VM 名称、SSH 别名、网关地址与端口，只保存在本地 gitignored 配置（`skills/remote-dev/local-targets.md`）中，不写入仓库。本文用角色名指代各节点：

| 角色 | Orca selector | 定位 |
| --- | --- | --- |
| 主远程节点 | `<primary-remote-selector>` | 远程主节点，优先承接较重的构建、测试、Agent 和并行 worktree |
| 轻量节点 | `<light-remote-selector>` | 轻量备用节点，适合 lint、类型检查、小脚本、短测试和文档任务 |
| 中等节点 | `<medium-remote-selector>` | 通用备用节点，适合中等 Linux 构建、独立模块和并行任务 |

只使用已有环境。不得新建、升级或产生付费资源。每次任务前重新检查可用性、容量、额度、Agent 登录态和仓库权限，不把历史状态当成永久承诺。

## 选择逻辑

1. 必须本机执行的任务留在 Mac：macOS/iOS 原生开发、GUI 交互、本机硬件、低延迟调试、依赖本机登录态且无法安全远端完成的任务。
2. 较轻、较短、远端准备成本高于执行收益的任务留在 Mac，或与相关任务批量处理。
3. 较重的 Linux 构建、测试、独立模块、可并行 worktree 和 Agent 任务优先主远程节点。
4. 主远程节点忙碌、额度不足或任务更轻时，中等节点承接中等任务；轻量节点只承接轻量任务，不把重构建或重 Agent 放到轻量节点。
5. 任务需要 GUI、特殊硬件、GPU 或额外凭证时，先确认目标环境具备条件；不具备就换节点或留在 Mac。
6. 远端 Agent 优先通过本机 Magpie Remote 共享模型访问，不要求在每个节点单独登录 Claude/Codex 供应商账号。Magpie 未配置或不可达时，不自动复制本机凭据；可执行已授权的 terminal 工作，Agent 验收标记为受阻。

## 模型与 Magpie Remote

- Mac 运行主 Magpie gateway，Tailscale 地址为 `<gateway-host>:<gateway-port>`，具体值见本地 gitignored 配置。三个远端节点各自运行 Magpie，并添加 `remote-magpie` provider `main` 指向主网关。
- 每个节点使用独立 gateway key，并按节点限制模型、并发和会话；不得把主网关的管理接口或供应商凭据暴露给节点。
- 默认模型：Claude Code 使用 `main/workbuddy-ai/hy4flash-free`；Codex 使用 `main/auto/deepseek-v4.1-flash`。允许的模型集合为 `workbuddy-ai/hy4flash-free`、`auto/hy4flash-free`、`auto/deepseek-v4.1-flash`、`our-free-model/hy4-flash-free`。
- 远端 Magpie 会为主 provider 增加 `main/` 前缀；配置 Agent 时使用完整 id。修改 key 的模型白名单后，运行 `magpie provider models main` 刷新目录，再设置 Agent 模型。
- 只用所有者选择的免费模型。供应商额度、登录态和模型可用性会变化，任务前用 `magpie provider test main` 做一次真实调用验证。

## 执行流程

1. 用 `orca status --environment '<selector>' --json` 确认目标环境 `runtime.state == ready` 且 `runtime.reachable == true`。
2. 用 `orca worktree ps --environment '<selector>' --json` 检查现有工作区和负载，避免重复创建。
3. 确认 repo 已在远端注册：`orca repo list --environment '<selector>' --json`。未注册时先在远端 clone，再 `orca repo add --environment '<selector>' --path '<remote-path>' --json`。
4. 创建独立任务工作区：`orca worktree create --repo <remote-repo-id> --environment '<selector>' --name <task-name> --setup skip --no-parent --json`。相关任务显式指定 parent。
5. 用返回的 `id:<repo-id>::<remote-path>` 创建 terminal 或启动 Agent：`orca terminal create --environment '<selector>' --worktree '<id>' ...`。
6. 在 worktree 内检查分支、`git status` 和针对性测试。报告只写实际运行的命令和结果。
7. 完成后关闭本任务启动的 terminal、Agent job 和服务。测试 worktree、临时 clone、快照和引导用 repo/workspace 在保存证据后删除；真实成果 worktree 保留，不擅自销毁预先存在的环境。

## 已试跑坑点（2026-12-23）

1. **远端 terminal 不能脱离 worktree 创建。** 未注册 repo 的节点会先报 `Remote terminal create requires --worktree`。引导路径是临时 `orca repo add --path <existing-remote-dir> --kind folder`，用返回的 `id:<repo-id>::<path>` 开 terminal，再 clone、`repo add` 真实 repo、创建独立 worktree。临时 folder repo 和引导目录必须在收尾删除。
2. **ready/reachable 不等于网络和容量都适合。** `status` 只证明 runtime 可用；容量要在 terminal 内用 `nproc`、`free -h`、`df -h` 实测。轻量节点本次可用内存约 597 MiB，普通和 shallow clone 均停滞，`git ls-remote` 20 秒超时（exit 124）。轻节点先做短连通性探测；失败时改用小快照或回退，不反复强派，不复制本机凭据。
3. **Mac 文件只能通过快照远端复核。** 检查 bot SOUL、安装状态等 Mac 专属内容时，上传带 SHA-256 清单的只读快照，在远端核对哈希和规则字段；报告注明这是快照检查，不是直接读取 Mac。
4. **校验器能力要分开。** 仓库权威审计以 `tools/skill_audit.py` 为准。`skill-creator/scripts/quick_validate.py` 的白名单不接受 `disable-model-invocation`、`compatibility`、`paths` 等仓库已使用的扩展字段；它的失败是工具 schema 差异，不能直接认定为技能损坏。
5. **远端命令要带环境并读回结果。** 后续 `terminal send/read/close` 都要重复 `--environment '<selector>'`，否则可能报 handle stale。`terminal send` 返回 accepted 不代表命令完成；先 `terminal read --screen` 核对结束标记和退出码，再重试或清理。
6. **repo 注册与 workspace 删除不是同一能力。** 临时 folder/git repo 的根 workspace 不能用 `worktree rm` 删除，会报 `Cannot delete the project root workspace`。当前 Orca 命令行没有 `repo remove`；删除实际目录后只能 `repo hide`，注册元数据仍留在 `repo list`。必须如实报告这条残留，不能声称完全无痕。

## 主远程节点恢复

主远程节点使用本机 SSH 隧道 `<local-tunnel-port>` 到 VM 服务端口 `<vm-service-port>`；端口、VM 名称和 SSH 别名见本地 gitignored 配置。VM 暂停或隧道退出后：

```sh
instabox resume <vm-name> --json
ssh -f -N -o BatchMode=yes -o ExitOnForwardFailure=yes -L 127.0.0.1:<local-tunnel-port>:127.0.0.1:<vm-service-port> <ssh-host-alias>
orca status --environment '<primary-remote-selector>' --json
```

若隧道恢复但 runtime 仍不可达，检查 VM 上的 `node orcad.js` 进程，并按电脑管家维护的 Instabox 运行目录重启；不要删除或重建 runtime 数据目录。

## 汇报

每个远程任务简要说明：选择了哪个环境、为什么、执行了什么、结果如何。若回退到 Mac，说明原因。不要只写“已分发”。
