<p align="center">
  <img src="./assets/readme/hero.jpg" width="100%" alt="Lora Skills，可安装、可复用的个人 Agent Skills 集合">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3da639?style=flat-square"></a>
  <a href="https://github.com/lora-sys/skills/actions/workflows/skill-governance.yml"><img alt="checks" src="https://img.shields.io/github/actions/workflow/status/lora-sys/skills/skill-governance.yml?branch=main&style=flat-square&label=checks"></a>
  <a href="docs/skills-catalog.md"><img alt="skills" src="https://img.shields.io/github/directory-file-count/lora-sys/skills/skills?type=dir&style=flat-square&label=skills"></a>
  <img alt="agents" src="https://img.shields.io/badge/agents-Claude%20Code%20%7C%20Codex%20%7C%20OpenCode-555?style=flat-square">
</p>

<p align="center">
  <strong>可安装、可组合、可审查的 Agent Skills</strong><br>
  由 <a href="https://github.com/lora-sys">lora-sys</a> 维护。每个技能是带 `SKILL.md` 的独立目录，<br>
  用 <a href="https://github.com/vercel-labs/skills"><code>skills</code></a> 命令行工具装进 Claude Code、Codex 或 OpenCode。
</p>

## 这个仓库是什么

| 取向 | 具体做法 |
| --- | --- |
| 原则先行 | `principle-*` 技能把「先质疑前提」「先做减法后加法」这类判断写成可调用规则。 |
| 真实验证 | 改动后在真实入口复跑；仓库自带审计脚本、单元测试和 CI。 |
| 人保留决定权 | 权限、删除和发布由人确认，工具只负责确定性检查。 |

所有技能都可以按名称显式调用。

## 安装

`skills` 命令行工具需要 Node.js 22.20 或更高版本。

不想开终端，就把下面的提示词粘给 Codex、Claude Code 或 OpenCode，并把其中的 `codex` 换成当前宿主：

```text
请通过 Skills CLI 将 lora-sys/skills 中的全部技能全局安装到 Codex。

执行：
npx skills add lora-sys/skills --skill '*' --agent codex --global --yes

完成后执行：
npx skills list --global --agent codex

请列出已安装的技能名称；若某一步失败，请保留错误输出并说明需要的权限或依赖。不要修改其他项目文件。
```

只装一个技能时，把提示词换成：

```text
请全局安装 lora-sys/skills 中的 lora-mode 到 Codex。

执行：
npx skills add lora-sys/skills --skill lora-mode --agent codex --global --yes

完成后执行：
npx skills list --global --agent codex
```

也可以自己执行。先列出技能，再全量安装到 Codex：

```bash
npx skills add lora-sys/skills --list
npx skills add lora-sys/skills --skill '*' --agent codex --global --yes
npx skills list --global --agent codex
```

其他宿主把 `codex` 换成 `claude-code` 或 `opencode`；只装一个技能时把 `'*'` 换成技能名。去掉 `--global` 就装到当前项目。

`skills` 把项目级技能装到 `.agents/skills/`，全局副本装到 `~/.agents/skills/`。Qoder 从 `~/.qoder-cn/skills/` 读取的副本不受 skills command-line tool 管理，修改后必须手动同步；漂移检查见 [AGENTS.md](AGENTS.md)。宿主不暴露专用技能时，直接读 `~/.agents/skills/<name>/SKILL.md` 并注明 fallback。

## 技能怎么选

日常任务交给 `lora-mode` 自动路由；也可以直接点名：

| 你想做的事 | 从这里开始 |
| --- | --- |
| 接手陌生项目、排查 bug、重构 | `lora-mode` 或 `debug` |
| 比较方案、定接口或数据模型 | `architecture-design` |
| 审查 PR、分支 diff 或本地改动 | `code-review`；多轮修复用 `review-loop` |
| 写 PRD、ADR、技术说明并过文档门禁 | `doc-studio` 和 `doc-guard` |
| 理清复杂问题、形成结论并做汇报 | `pyramid-thinking`；由 `lora-mode` 在输入、分析、验证、表达和呈现阶段默认调用 |
| 用采访式写作写个人观点文章或教程 | `oil-write` |
| 设计新功能流程、简化操作或排查中断 | `oil-ux` |
| 做页面、组件、视觉与动效 | `oil-ux` → `oil-ui` → `oil-frontend`；动效用 `oil-motion-effect` |
| 从真实入口验收功能 | `functional-verification` |
| 画架构图、流程图、时序图 | `archify` |
| 做演示文稿 | `presentation-builder` |

## 仓库结构

主要目录：

```text
skills/<name>/SKILL.md   # 技能入口；frontmatter 决定能否被发现
skills/<name>/*          # references、scripts、templates 等按需读取
assets/                  # README 图片
docs/                    # 治理、迁移与技能目录
trace-evals/             # 盲测、夹具与历史结果
tools/                   # 仓库审计脚本与 CI 镜像
```

## 技能目录

技能按七类用途组织。完整列表和逐项链接见 [技能目录](docs/skills-catalog.md)；Pstack 迁移状态见 [覆盖清单](docs/pstack-skill-coverage.md)。

## 参与贡献

Issue 和 PR 都欢迎。操作规则与护栏见 [AGENTS.md](AGENTS.md)。

1. 从 `main` 拉分支，只改任务涉及的文件。
2. 新技能放进 `skills/<name>/SKILL.md`，frontmatter 必须通过 `tools/skill_audit.py`；带脚本的技能应在正文说明执行边界和验证方法。
3. 提交前必须通过下面的检查；失败就修，不放宽阈值。
4. 提交信息按 AGENTS.md 的 Conventional Commits 约定。
5. PR 写清改动、验证命令和真实结果；提交内容护栏见 AGENTS.md。

<details>
<summary>提交前检查</summary>

```bash
python3 tools/skill_audit.py
python3 tools/check_host_policy.py
python3 tools/check_pstack_coverage.py
python3 tools/check_skill_routes.py
python3 tools/agent_text_inventory.py --check
python3 tools/ablation_prereg.py --check
python3 tools/check_doc_references.py
python3 tools/sync_oil_companions.py
python3 tools/sync_ai_style_catalog.py --check
python3 tools/generate_ai_tone_corpora.py --check --output-dir trace-evals/ai-tone/synthetic
python3 tools/ai_tone_benchmark.py --corpus trace-evals/ai-tone/synthetic/dev.json
python3 tools/ai_tone_benchmark.py --corpus trace-evals/ai-tone/synthetic/holdout.json
python3 tools/ai_tone_benchmark.py
python3 tools/ai_tone_benchmark.py --corpus trace-evals/ai-tone/adversarial.json
python3 tools/skill_test_map.py --check
tools/run_doc_guard_ci.sh --skip-install
npx skills add . --list
```

CI 还会运行 fixture 回归；完整定义以 `.github/workflows/` 为准。

</details>

## 维护与评测

自动化检查与人工判断的边界见 [技能治理](docs/skill-governance.md)，流程和迁移依据见 [工程工作流](docs/engineering-workflow.md)。

[`trace-evals/`](trace-evals/) 用盲测回归真实轨迹里犯过的错：`lora-mode-trace-evals.md` 含 24 道评估题，`test-plan.md` 记录盲测方法和逐轮结果，`final-report.md` 对比优化前后的正确率、token 与调用数。技能内部的 `evals/` 守各自技能，与前者分工不同。[技能验证归属](docs/skill-verification.md)与 [`skill-test-map.json`](trace-evals/skill-test-map.json) 提供从上向下、从下向上的测试归属审计。

## 来源与许可证

集合元数据与自有技能以 MIT 发布，见 [LICENSE](LICENSE)。第三方技能可能携带自己的许可证或上游归属，以对应技能目录中的 `LICENSE` 为准；完整来源汇总见 [NOTICE 文件](NOTICE)。`oil-ui` 和 `oil-frontend` 是上游镜像，`oil-ux` 和 `oil-motion-effect` 由 oil-ui 同步，规则见 [AGENTS.md](AGENTS.md)。
