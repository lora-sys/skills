# Pstack 迁移验收记录（2026-12-10）

## 范围与基线

- Lora Skills 远端：`f7a65dc701776d646ede65f83abcd3c949213886`
- Pstack / Cursor Plugins：`c1a4e9f5775f9230341c4863b8cbf2be90d668d8`
- 审计 Pstack `skills/` 全部 60 个目录。处置表见 `docs/engineering-workflow.md`。
- 保留 Lora 的模型、低成本优先、推理等级、审查预算和子代理模型配置。本轮未改调度体系。
- held-out `skills/lora-mode/evals/EVALS.md` 未修改；`git diff --exit-code -- skills/lora-mode/evals/EVALS.md` 通过。

## 自动化检查

| 检查 | 结果 |
|---|---|
| `python3 -m unittest discover -s tools -p 'test_*.py' -v` | 110 tests，OK |
| `python3 tools/skill_audit.py --base HEAD` | 0 errors，0 warnings |
| `python3 tools/check_host_policy.py` | 0 errors |
| `python3 tools/agent_text_inventory.py --check` | 325 files，无未分类项 |
| `python3 tools/ablation_prereg.py --check` | valid |
| `git diff --check` | 通过 |
| README / lora-mode 字节预算 | 12,261 / 12,288；8,999 / 9,000 |
| 安装漂移 | 4,773 个 tracked 文件加新增文件，0 drift |
| Skills CLI 发现 | 31 个仓库技能 |
| Statechart 前序实测 | Lean live 18/18；完整套件 487/487；本轮未再改 Statechart |

## 宿主实测

宿主调用统一使用 `auto/deepseek-v4.1-flash`；OpenCode 使用 `magpie/auto/deepseek-v4.1-flash`。隔离 fixture 位于 `/tmp/lora-audit.I5lOji/`，原始 JSONL 同目录。

| 场景 | 实际结果 | 状态 |
|---|---|---|
| R07 局部 CLI 修改 | 只改一处字符串，运行 `python3 cli.py` 得到预期输出，exit 0 | execution PASS；自动 discovery 未加载 lora-mode |
| R08 跨模块迁移 | 显式 `$architecture-design` 原生加载，比较两种顺序并验证最终入口 | 独立技能 PASS；普通任务自动加载 lora-mode/architecture-design 未发生 |
| R09 性能测量 | 显式 `/lora-mode` 后读取 perf-issue，真实入口配对 60 轮；652.4ms → 645.1ms，并报告噪声和剩余行为等待 | execution PASS |
| R10 并行 worker | 两个单层 worker 各拥有一个文件，kickoff 首行有绝对 worker-contract 路径，主代理读盘验收 | PASS |
| R11 显式 `$sharpen` | OpenCode 原生 `skill` 工具加载 sharpen，读取项目材料并交付重写提示词，未实施 | OpenCode PASS |
| R11 Codex | 当前 ChatGPT 账号拒绝 `auto/deepseek-v4.1-flash`，模型尚未执行 | BLOCKED：宿主账号模型策略，不是技能失败 |

OpenCode 普通任务没有自动调用 `skill` 工具，即使常驻入口和 Codex policy 允许隐式调用。显式 `$skill` 与 `/lora-mode` 均可用。Codex 因账号不支持指定模型，无法完成本轮真实调用。两项均不冒充通过。

## 修复与复测

- 首轮 R10 缺少绝对 worker 文件指针。已把要求提升到常驻入口并重新安装；复测 kickoff 首行符合契约。
- 首轮 R08 未调用架构技能。已强化路由措辞、为自动路由技能写入 `allow_implicit_invocation: true` 并安装。普通任务仍未自动加载；直接调用架构技能通过。
- 新增宿主策略检查及 4 个测试，CI 已接入。显式技能在 Claude 与 Codex 的策略必须一致。

## 未完成或受限

- OpenCode 自动 discovery 在本轮环境未触发，原因未确定；显式调用可用。
- Codex 指定模型被 ChatGPT 账号拒绝，未取得 execution 证据。
- R08 经 `/lora-mode` 的间接架构路由未成功；不能写成通过。
- 未运行完整 held-out suite，只运行新增定向场景和治理测试。
- 未提交、未推送，也未删除已安装的 video-publisher 副本。


## 全量引入复测（2026-12-10，取代上文“不引入”策略）

用户随后要求完整引入全部 Pstack 技能。当前上游 `main` 为 `c1a4e9f5775f9230341c4863b8cbf2be90d668d8`，共 60 个目录。

- 59 个目录迁入：49 个普通导入、8 个共享融合、2 个改名；仅 `poteto-mode` 排除。
- 非排除技能共 623 个上游文件，本地无缺失；逐文件 SHA-256 见 `docs/pstack-skill-coverage.json`。
- 仓库当前 82 个技能全部写入 README；Skills CLI 发现 82 个。
- `poteto-help` → `lora-help`；`setup-pstack` → `setup-lora-skills`，后者不写模型配置。
- 每个迁入技能保留 LICENSE、references、scripts、agents，并叠加 Lora 权限与模型覆盖。
- 24 个 `principle-*` 均为独立技能；figure-it-out 与决策日志的重复 playbook 改为加载独立 skill。
- `lora-mode` 新任务先加载 `in-your-own-words`；所有 prose 与回复交付前加载 `unslop`，`sharpen` 仅显式触发；审查前必须执行 `no-comments`。

定向复测 R12 在 OpenCode 实际加载 `lora-mode`、`in-your-own-words`、`no-comments` 和 `unslop`。worker kickoff 首行包含绝对 worker-contract 路径；子代理完成注释审查后，主代理读盘、运行正常与回归检查，再用 `unslop` 定稿。派发 worker 时另要求其读取 `show-me-your-work` 并记录决策轨迹。

治理结果：113 tests OK；skill audit、host policy、Pstack coverage、text inventory、ablation preregistration 与 `git diff --check` 通过。82 个技能已安装到 Claude Code、Codex、OpenCode；最后重新安装 `review-loop` 消除 3 个副本的编辑漂移。

OpenCode 普通任务自动 discovery 与 Codex 指定模型的宿主限制仍未解除；上节记录保留，不把显式调用通过写成自动触发通过。


## 路由重写与提交前复测

按上游语义修正触发后，主文件只保留常驻契约和高层路由；24 个原则由索引直接路由到 leaf；专项矩阵覆盖全部技能。新增 `tools/check_skill_routes.py`，任何技能缺少入口都会使 CI 失败。

- R13：显式 `/lora-mode` 审查任务依次加载 `lora-mode`、`no-comments`、`in-your-own-words`、`code-review`。首轮仅口头声称执行 no-comments，强化为强制加载后复测通过。
- R14：两个 worker 的 kickoff 首行均为绝对 worker-contract 路径，第二行要求读取 show-me-your-work；两个 worker 各写 `agent-a/decisions.tsv` 与 `agent-b/decisions.tsv`，记录基线、修改、验证、证据和结果。
- 普通汇报只要求 unslop；sharpen 仅显式触发。no-comments 仅在审查前触发，不再误写为每个 diff 必跑。
- Statechart 全量复测退出码 0，TLC 与 Lean live 测试包含在本次运行中。
