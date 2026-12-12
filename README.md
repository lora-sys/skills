<p align="center">

  <img src="./assets/readme/hero.jpg" width="100%" alt="Lora Skills，可安装、可复用的个人 Agent Skills 集合">

</p>

由 **lora-sys** 维护。每个技能是含 `SKILL.md` 的独立目录，可用 [`skills`](https://github.com/vercel-labs/skills) 命令行工具安装到 agent 里。

当前推荐入口：先列出技能，再按名称安装；仓库修改后必须重跑下方维护检查。

## 安装提示词

将以下内容粘贴到 Codex：

```bash
请通过 Skills CLI 将 lora-sys/skills 中的全部技能全局安装到 Codex。

执行：
npx skills add lora-sys/skills --skill '*' --agent codex --global --yes

完成后执行：
npx skills list --global --agent codex

请列出已安装的技能名称；若某一步失败，请保留错误输出并说明需要的权限或依赖。不要修改其他项目文件。
```

如果只需要一个技能，请替换 `--skill '*'`：

```bash
请全局安装 lora-sys/skills 中的 lora-mode 到 Codex。

执行：
npx skills add lora-sys/skills --skill lora-mode --agent codex --global --yes

完成后执行：
npx skills list --global --agent codex
```

## 手动安装

先列出本仓库可用技能：

```bash
npx skills add lora-sys/skills --list
```

安装一个技能到当前项目：

```bash
npx skills add lora-sys/skills \
  --skill lora-mode \
  --agent codex
```

全局安装全部技能到 agent：

```bash
npx skills add lora-sys/skills \
  --skill '*' \
  --agent codex \
  --global \
  --yes
```

`skills` 会把 Codex 的项目级技能安装到 `.agents/skills/`，全局共享副本安装到 `~/.agents/skills/`。Codex 可能隐藏显式专用技能；宿主不暴露时读取 `~/.agents/skills/<name>/SKILL.md`，并注明 fallback。安装后可检查：

```bash
npx skills list --global --agent codex
```

## Skills

每个目录都可独立显式调用；`lora-mode` 按任务加载。全部 60 个 Pstack 目录的迁移状态见 [覆盖清单](docs/pstack-skill-coverage.md)。

- **工程路由与审查**：[lora-mode](skills/lora-mode/) · [lora-help](skills/lora-help/) · [setup-lora-skills](skills/setup-lora-skills/) · [architecture-design](skills/architecture-design/) · [architect](skills/architect/) · [arena](skills/arena/) · [interrogate](skills/interrogate/) · [blast-radius](skills/blast-radius/) · [code-review](skills/code-review/) · [review-loop](skills/review-loop/) · [council](skills/council/) · [modernize](skills/modernize/)
- **理解与表达**：[in-your-own-words](skills/in-your-own-words/) · [sharpen](skills/sharpen/) · [reframe](skills/reframe/) · [bro](skills/bro/) · [how](skills/how/) · [why](skills/why/) · [teach](skills/teach/) · [recall](skills/recall/) · [ketchup](skills/ketchup/) · [ketchup-video](skills/ketchup-video/) · [technical-writing](skills/technical-writing/) · [engineering-writing](skills/engineering-writing/) · [unslop](skills/unslop/) · [doc-guard](skills/doc-guard/) · [doc-studio](skills/doc-studio/)
- **实现与验证**：[tdd](skills/tdd/) · [typescript-best-practices](skills/typescript-best-practices/) · [create-verification-skill](skills/create-verification-skill/) · [maintain-verification-skill](skills/maintain-verification-skill/) · [functional-verification](skills/functional-verification/) · [create-formal-verification-skill](skills/create-formal-verification-skill/) · [maintain-formal-verification-skill](skills/maintain-formal-verification-skill/) · [statechart](skills/statechart/) · [benchmark-checklist](skills/benchmark-checklist/) · [figure-it-out](skills/figure-it-out/) · [show-me-your-work](skills/show-me-your-work/) · [swarm](skills/swarm/) · [debug](skills/debug/) · [remote-dev](skills/remote-dev/) · [github-gem-seeker](skills/github-gem-seeker/)
- **清理与改进**：[no-comments](skills/no-comments/) · [no-prose](skills/no-prose/) · [correct](skills/correct/) · [reflect](skills/reflect/) · [automate-me](skills/automate-me/)
- **设计与可视化**：[oil-ui](skills/oil-ui/) · [oil-frontend](skills/oil-frontend/) · [emil-design-eng](skills/emil-design-eng/) · [archify](skills/archify/) · [html-communication](skills/html-communication/) · [interactive-teaching-page](skills/interactive-teaching-page/) · [presentation-builder](skills/presentation-builder/) · [generate-image](skills/generate-image/) · [lora-visual](skills/lora-visual/) · [make-bot-ui](skills/make-bot-ui/)
- **协作与专项**：[grill-me-with-docs](skills/grill-me-with-docs/) · [leaving-pr-comments](skills/leaving-pr-comments/) · [file-upload](skills/file-upload/)
- **Principles**：[principle-attack-the-premise](skills/principle-attack-the-premise/) · [principle-boundary-discipline](skills/principle-boundary-discipline/) · [principle-build-the-lever](skills/principle-build-the-lever/) · [principle-encode-lessons-in-structure](skills/principle-encode-lessons-in-structure/) · [principle-exhaust-the-design-space](skills/principle-exhaust-the-design-space/) · [principle-experience-first](skills/principle-experience-first/) · [principle-explain-the-number](skills/principle-explain-the-number/) · [principle-fix-root-causes](skills/principle-fix-root-causes/) · [principle-foundational-thinking](skills/principle-foundational-thinking/) · [principle-guard-the-context-window](skills/principle-guard-the-context-window/) · [principle-laziness-protocol](skills/principle-laziness-protocol/) · [principle-make-operations-idempotent](skills/principle-make-operations-idempotent/) · [principle-migrate-callers-then-delete-legacy-apis](skills/principle-migrate-callers-then-delete-legacy-apis/) · [principle-minimize-reader-load](skills/principle-minimize-reader-load/) · [principle-model-the-domain](skills/principle-model-the-domain/) · [principle-never-block-on-the-human](skills/principle-never-block-on-the-human/) · [principle-outcome-oriented-execution](skills/principle-outcome-oriented-execution/) · [principle-prove-it-works](skills/principle-prove-it-works/) · [principle-redesign-from-first-principles](skills/principle-redesign-from-first-principles/) · [principle-separate-before-serializing-shared-state](skills/principle-separate-before-serializing-shared-state/) · [principle-sequence-verifiable-units](skills/principle-sequence-verifiable-units/) · [principle-subtract-before-you-add](skills/principle-subtract-before-you-add/) · [principle-test-behavior-not-implementation](skills/principle-test-behavior-not-implementation/) · [principle-type-system-discipline](skills/principle-type-system-discipline/)

## 维护约定

仓库是所有技能的权威来源。安装、漂移检测、验证和同步规则见 [`AGENTS.md`](AGENTS.md)；自动化检查与人工判断的边界见 [`技能治理`](docs/skill-governance.md)。

```bash
python3 tools/skill_audit.py
python3 tools/check_host_policy.py
python3 tools/agent_text_inventory.py --check
python3 tools/ablation_prereg.py --check
python3 -m unittest discover -s skills/doc-guard/tests -v
python3 -m unittest discover -s skills/doc-studio/tests -v
python3 skills/doc-studio/scripts/audit.py AGENTS.md README.md docs
python3 -m unittest discover -s tools -p 'test_*.py' -v
npx skills add . --list
```

不要提交测试截图、临时构建产物、真实密钥或私有数据。带脚本的技能应在正文中说明执行边界和验证方法。

## Trace 评测集（trace-evals/）

`trace-evals/` 是盲测评估集，回归 lora-mode 的路由、权限与流程行为。与技能目录内的 `evals/` 分工：后者是干净会话盲测回归库，守技能自身；前者守「真实轨迹里犯过的错」。

- `lora-mode-trace-evals.md`：24 题评估集，每题含考察规则、历史出处、盲派发 prompt 与 Pass/Fail 判据
- `test-plan.md`：盲测方法（pi subagent 干净会话，加载 `SKILL.md` 全文加沙箱）与逐轮运行记录
- `final-report.md`：优化前后正确率、token、调用数对比
- `routing-cases.json`：R01–R15 匿名路由探针，discovery 与 execution 分臂记分
- `doc-guard-routing*`：R12/R13 的 8 次干净会话结果与首轮失败证据；`doc-quality/`：语料、rubric、试点、回归与仓库审计
- `doc-guard-legacy.json`：旧文档分批迁移 backlog
- `session-audit-20261206.md` / `.json`：本机会话只读基线；只有聚合、日期和哈希 ID，不含原始 prompt
- `agent-text-inventory.md` / `.json`：agent-facing 文本清单、策略归属、字节预算与 enforcement 候选
- `pstack-migration-20261210.md`：迁移验收与受限项
- `routing-baseline.md` / `.json`：R01–R06 的 discovery 与 execution 基线；安装副本不含 `evals/`
- `ablation-preregistration.json` / `.sha256`：付费 A/B/C 消融的冻结方案、arm 调度 seed 与阻断条件
- 消融干跑：`python3 tools/context_ablation.py --dry-run` 只输出冻结调度与阻断原因，不调用模型
- `fixtures/`：源码夹具与 git 夹具构建配方

修改 lora-mode 后按 `test-plan.md` 跑对应题目；held-out 6 题（Q03/Q08/Q10/Q15/Q17/Q24）不参与优化迭代，只在终验时首跑，用于识别过拟合。

## 来源与许可证

本仓库的集合元数据与自有技能以 MIT 许可证发布。技能可能携带自己的许可证或上游归属，使用时应以对应技能目录中的 `LICENSE` 为准。第三方来源汇总见仓库根目录 [`NOTICE`](NOTICE)。

| Skill | 来源与归属 |
| ---------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `interactive-teaching-page` | lora-sys 创建，MIT；原始许可文件保留于技能目录。 |
| `lora-visual` | 改编自 [oil-oil/oil-visual](https://github.com/oil-oil/oil-visual)，MIT；上游版权与许可见技能目录内的 `THIRD_PARTY_NOTICES.md`。 |
| `unslop` | 源自 [Cursor Plugins pstack/unslop](https://github.com/cursor/plugins/tree/main/pstack/skills/unslop)，作者 Lauren Tan，MIT；上游许可文件保留于技能目录。 |
| `doc-guard` | lora-sys 创建；prose 引擎与规则来自 [GUCCI-atlasv/naturable-rules](https://github.com/GUCCI-atlasv/naturable-rules) `1.2.0`，引擎 MIT，规则数据 CC BY 4.0；许可见技能目录。 |
| `lora-mode` | lora-sys 维护；接手与审查方法参考 [t3dotgg/tstack takeover](https://github.com/t3dotgg/tstack/blob/main/skills/takeover/SKILL.md) 与 [backnotprop/pstack](https://github.com/backnotprop/pstack)，按本仓库流程改写。 |
| `modernize` / `council` / `leaving-pr-comments` | 改编自 [t3dotgg/tstack](https://github.com/t3dotgg/tstack/tree/1085050f3baed1ac724caa4a8166145fb2ac88af/skills)，MIT；流程按本仓库规则改写。 |
| 其余技能 | 由 lora-sys 策展并作为本个人工作流集合的一部分维护。 |
| `generate-image` | lora-sys 创建，MIT；改编自 [K-Dense-AI/claude-scientific-writer](https://github.com/K-Dense-AI/claude-scientific-writer)，后端换为七牛云 Modelink。 |
| `presentation-builder` | lora-sys 创建，MIT；基于 PPTD 格式 + 浏览器端 WASM PPTX 写入器。 |
| `create-formal-verification-skill` / `maintain-formal-verification-skill` / `statechart` | 源自 [pstack](https://github.com/cursor/plugins/tree/c1a4e9f5775f9230341c4863b8cbf2be90d668d8/pstack/skills)，Lauren Tan，MIT；许可见各目录 `LICENSE`。 |
| `bro` / `in-your-own-words` / `sharpen` / `reframe` | 改写自同一 pstack commit，Lauren Tan，MIT；保留目录许可证。 |
| `oil-frontend` | 源自 [oil-oil/oil-frontend](https://github.com/oil-oil/oil-frontend)，MIT；以镜像方式跟踪上游，每日自动同步。 |
| `oil-ui` | 源自 [oil-oil/oil-ui](https://github.com/oil-oil/oil-ui)，MIT；以镜像方式跟踪上游，每日自动同步。 |
| `debug` / `code-review` | 改编自 [NanmiCoder/ajiang-vibe-coding-skills](https://github.com/NanmiCoder/ajiang-vibe-coding-skills)，MIT；上游 `LICENSE` 保留于各技能目录。 |
| `archify` | tt-a1i (Archify)，MIT；见目录内 `LICENSE-MIT`。 |

修改技能后运行上方维护检查。
