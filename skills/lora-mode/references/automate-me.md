# automate-me: 捕获用户工作方式为 -mode skill

**适用**：用户说 “automate me”、“create/update/refresh my -mode skill”、“turn/capture my preferences or working style into a skill”，或希望代理遵循其工作方式。产出是一份定制的 `<handle>-mode` skill。

本流程编排三件事：本参考中的历史挖掘、`playbooks/skill-authoring.md`（加载 skill-creator）与 `skill:unslop`。权限、模型、宿主工具按 `skill:lora-mode` 与 `references/host-adapters.md`；未获授权不提交、推送、开 PR 或部署。

## 步骤

0. **定位技能目录与现有 skill。** 按 `references/host-adapters.md` 找当前宿主技能目录；检查是否已有 `-mode` skill。若存在，先确认是更新现有 skill（重复运行默认）还是从头开始（少见，先问原因）。更新模式只挖掘上次编辑后的历史（`git log -1 --format=%cI <path>`），第 2 步只问变化与缺口，第 4 步原地编辑：保留未被否定的章节，用新证据修订，只为真正的新规则加章节。
1. **挖掘本工作区历史。** 只读当前工作区的会话目录，不跨项目 glob：Cursor 用系统提示指定的 `agent-transcripts/`；Claude Code 用 `~/.claude/projects/<slug>/*.jsonl`；Pi 用 `~/.pi/agent/sessions/--<slug>--/*.jsonl`；Codex 用 `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl` 且只保留首行 `payload.cwd` 等于工作区路径的文件；其他宿主用其工作区会话目录。按时间切片并行子代理（如最近 2–4 周切 3 片），每片只读指定路径，返回带证据指针的模式列表。默认信号：回复偏好、委派习惯、验证姿态、代码与 prose 纪律、流程约定、元偏好。跨切片交叉核对：2 片以上出现为高置信，孤立信号通常丢弃。
2. **直接询问用户。** 历史挖掘会漏掉意图；用宿主结构化提问工具（见 `references/host-adapters.md`）确认更新/新建，再按区域追问；结构化轮次后留一个自由文本问题。不要一次抛 20 个问题。
3. **聚类发现。** 把合并信号分成实际适用的章节：Response style、Autonomy、Understand first、Subagents、Prose / code discipline、Review and verify、Process、Skills。参考 lora-mode 的粒度但不要抄内容；用户规则不等于 lora-mode 规则。
4. **起草 skill。** 按 `playbooks/skill-authoring.md` 使用 create-skill 写作。路径：沿用现有 mode skill 的分类；新 mode 优先 `<skills>/<handle>/<handle>-mode/SKILL.md`（仓库已有个人分类时），否则默认项目内 `<skills>/<handle>-mode/SKILL.md` 或用户级技能目录。handle 用用户名字或自选标识。description 触发用户名 + `/<handle>-mode` 等触发面，保持单个 YAML scalar。frontmatter 默认 `disable-model-invocation: true`（显式调用）；仅当用户明确要求每轮生效时关闭。宿主显式策略按 skill-authoring 同时写 Codex 元数据。
5. **迭代 prose。** 对每一行应用 `skill:unslop` 与 create-skill 写作规范；把草稿给用户反馈，预期多轮，狠删。mode skill 不是手册。
6. **落盘。** 仓库是事实源：写到仓库 `skills/`，再按 `AGENTS.md` 同步安装副本；不要直接编辑安装副本。提交、PR 与发布遵守 `references/authorization.md` 与用户授权，不推送默认分支。

## 护栏

- 不对单次对话过拟合：出现一次又被否定的偏好是噪声；多次出现才固化。
- 不耍聪明：不复述其他 skill 的内容；规则写成可执行的短句。
- 命名保持通用：祈使句用“用户/the user”，不写作者名。
- 不强行对称：没有值得写的流程规则就省略 Process 章节。
- 不发明未发生的规则；每条规则要有证据或用户确认。

## 评估与不适用

- `-mode` skill 是主观产出，不做 create-skill 式 benchmark；与用户做 vibe check：读起来像不像本人、有没有漏掉关键点。仅当触发准确率成为实际问题时才做 description 优化。
- 不适用：只要任务专用 skill（非工作方式）→ `playbooks/skill-authoring.md`；只要捕获单一窄流程（如 commit message 写法）→ 普通 skill。
