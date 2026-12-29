# 宿主适配

技能定义任务，宿主提供工具。只传宿主 schema 接受的字段。某项能力不存在时使用下表的本地替代；无法替代才在报告中写 `Skipped in <host>: <step>. <reason>.`，然后继续不依赖它的步骤。

## 工具与路径

| 能力 | Claude Code | Codex | OpenCode | Cursor |
|---|---|---|---|---|
| 子代理 | `Agent` | `spawn_agent` | `task` | `Task` |
| 结构化提问 | `AskUserQuestion`；无此工具时用文本 | 宿主提供的提问工具，否则文本 | 宿主提供的提问工具，否则文本 | `AskQuestion` |
| 待办 | 会话提供的待办工具，否则文本清单 | 宿主提供的待办工具，否则文本 | 宿主提供的待办工具，否则文本 | 内置待办 |
| 项目技能目录 | `.claude/skills/` | `.agents/skills/` | `.agents/skills/` | `.cursor/skills/` |
| 全局技能目录 | `~/.claude/skills/` | `~/.agents/skills/` | `~/.config/opencode/skills/` | `~/.cursor/skills/` |
| 持续循环 | `/loop`（会话支持时） | 宿主调度或定时入口 | 宿主调度或定时入口 | `/loop`（会话支持时） |
| Transcript | `~/.claude/projects/<slug>/<session>.jsonl`，子代理在同名 `subagents/` 下 | 使用 Codex 实际会话目录 | 使用 OpenCode 实际会话目录 | `~/.cursor/projects/<slug>/agent-transcripts/` |
| PR 操作 | `gh` 或宿主的 forge 工具 | `gh` 或宿主的 forge 工具 | `gh` 或宿主的 forge 工具 | `gh` 或宿主的 forge 工具 |

路径与会话格式随宿主版本变化。接手任务时先定位真实文件，不凭上表拼出路径后直接读取。只读当前工作区对应的 transcript。

## 技能调用与元数据

- Claude Code 通过 `Skill` 调用；`disable-model-invocation: true` 使技能只允许显式调用。
- Codex 通过原生 `$skill` 等机制调用；显式调用技能在 `agents/openai.yaml` 写 `policy.allow_implicit_invocation: false`。当前 Codex 版本会把这类技能从模型可见列表隐藏，端到端显式调用尚未验证；不要把“元数据存在”写成“调用已通过”。
- `npx skills` 负责发现和安装。独立调用共用同一份 `SKILL.md`，不另建命令解释层。Codex/OpenCode 的全局共享副本实际位于 `~/.agents/skills/`，OpenCode 的 `~/.config/opencode/skills/` 是安装入口。
- 只按当前阶段隐式调用：排错用 `skill:debug`，前端按需选 `skill:oil-ux`、`skill:oil-ui`、`skill:oil-frontend`、`skill:oil-motion-effect`，行为变更后验收用 `skill:functional-verification`，工程写作用 `skill:engineering-writing`，仓库文档审稿或定稿用 `skill:doc-guard`。
- 其他技能只在用户点名或已启用的流程、固定步骤要求时读取。只有用户点名才能启动 `skill:lora-mode`。隐式调用不扩大权限。两种宿主的调用策略必须一致。
- 显式技能被宿主隐藏时，读取安装目录中的 `SKILL.md` 作为 fallback，并在报告注明。fallback 证明正文被执行，不计为原生 discovery。OpenCode 当前把 `disable-model-invocation: true` 解析为 `autoinvoke=false`；实测显式任务 3/3 读取文件，0/3 使用原生 `skill` 工具。
- Cursor 的 automations、Bugbot 和 cloud agent 不是通用依赖。没有对应能力时跳过宿主专属步骤，不复制 Cursor 配置。

## 委派字段

- 只读调查使用宿主的只读子代理类型，并在 kickoff 明确禁止写文件；主代理之后检查工作区。
- 隔离实现使用 worktree 或等价的独立目录。先指定基线和 branch/commit，再让 worker 开始。
- 宿主默认后台运行时，不强行同步等待；主代理继续独立工作，完成后核对结果。
- 上游 Cursor 模型 slug 不直接传给其他宿主。模型选择完全来自 Lora 当前配置。

## 验证边界

安装检查覆盖技能目录、名称、frontmatter、宿主元数据和 `npx skills` 的发现结果。代表性显式调用必须记录宿主、技能、实际加载路径和结果。源码级适配不等于该宿主已实测。

来源：改写自 pstack `docs/harness/claude-code.md` 与 Codex policy 脚本，commit `c1a4e9f5775f9230341c4863b8cbf2be90d668d8`，MIT。目录与调用方式以当前安装宿主为准。
