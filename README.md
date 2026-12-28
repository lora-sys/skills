<p align="center">
  <img src="./assets/readme/hero.jpg" width="100%" alt="Lora Skills 的个人 Agent Skills 集合">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3da639?style=flat-square"></a>
  <a href="https://github.com/lora-sys/skills/actions/workflows/skill-governance.yml"><img alt="checks" src="https://img.shields.io/github/actions/workflow/status/lora-sys/skills/skill-governance.yml?branch=main&style=flat-square&label=checks"></a>
  <a href="docs/skills-catalog.md"><img alt="skills" src="https://img.shields.io/github/directory-file-count/lora-sys/skills/skills?type=dir&style=flat-square&label=skills"></a>
</p>

# 个人 Agent Skills

由 [lora-sys](https://github.com/lora-sys) 维护的个人技能库。每个技能都是一个带 `SKILL.md` 的目录，可安装到 Claude Code、Codex、OpenCode 等宿主。

## 范围

- `skills/` 是个人技能的唯一权威源。
- 安装目录是生成副本，不能作为维护入口。
- 宿主自带或宿主专用的技能属于适配层，不属于本仓库的个人技能集合。
- 所有技能都可以按名称显式调用。自有技能中只有 `debug` 保留隐式调用（bug 类问题自动路由），`lora-mode` 是完整工作流的显式入口；`oil-ui`、`oil-frontend`、`oil-ux`、`oil-motion-effect` 作为上游镜像例外保留隐式调用。其余技能都必须显式调用。

## 安装

`skills` 命令行工具需要 Node.js 22.20 或更高版本。

全量安装到 Codex：

```bash
npx skills add lora-sys/skills --skill '*' --agent codex --global --yes
npx skills list --global --agent codex
```

把 `codex` 换成 `claude-code` 或 `opencode` 可安装到其他宿主。只装一个技能时，把 `'*'` 换成技能名；去掉 `--global` 可安装到当前项目。

`skills` command-line tool 管理 `.agents/skills/` 和全局安装副本。Qoder 的 `~/.qoder-cn/skills/` 需要单独同步；安装后运行 [AGENTS.md](AGENTS.md) 中的漂移检查。

## 技能怎么选

除 bug 类问题自动路由到 `debug`，以及 `oil-ui`、`oil-frontend`、`oil-ux`、`oil-motion-effect` 沿用上游隐式调用外，其余技能都按名称点名调用；需要完整 Lora 工作流时点名 `lora-mode`。用户明确要求自主执行时，直接读取 [autonomous-run](skills/lora-mode/playbooks/autonomous-run.md)，无需先调用整个 `lora-mode`：

| 你想做的事 | 从这里开始 |
| --- | --- |
| 接手陌生项目、重构、完整工作流 | `lora-mode` |
| 排查 bug 或异常行为 | `debug`（自动路由） |
| 比较方案、定接口或数据模型 | `architecture-design` |
| 查工程原则或 TypeScript 规则 | `engineering-principles` |
| 审查 PR、分支 diff 或本地改动 | `code-review`；多轮修复用 `review-loop` |
| 写 PRD、ADR、技术说明 | `doc-studio` 和 `doc-guard` |
| 理清复杂问题并形成结论 | `pyramid-thinking` |
| 设计新功能流程、简化操作或排查中断 | `oil-ux` |
| 做页面、组件、视觉与动效 | `oil-ux` → `oil-ui` → `oil-frontend`；动效用 `oil-motion-effect` |
| 从真实入口验收功能 | `functional-verification` |
| 画架构图、流程图、时序图 | `archify` |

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

完整列表见 [技能目录](docs/skills-catalog.md)，Pstack 迁移状态见 [覆盖清单](docs/pstack-skill-coverage.md)。

## Magpie 路由快照

Magpie 的 `~/.config/magpie/skill-router/` 是本机生成状态，不属于本仓库。运行以下命令让 Magpie 按当前配置重写宿主入口：

```bash
magpie library sync
```

目录名是生成快照 ID。不要根据目录名手工删除未引用快照；应使用 Magpie 提供的回收机制。当前宿主到底使用哪份路由，以宿主入口的符号链接为准。

## 参与贡献

Issue 和 PR 都欢迎。操作规则与护栏见 [AGENTS.md](AGENTS.md)。

1. 从 `main` 拉分支，只改任务涉及的文件。
2. 新技能放进 `skills/<name>/SKILL.md`，并通过 `tools/skill_audit.py`。
3. 提交前运行下面的检查；失败就修，不放宽阈值。`trace-evals/doc-guard-baseline.json` 只登记未改动行的既有 doc-guard error；改动行上的 finding 永不被基线豁免，新增问题必须修复。
4. 提交信息使用 Conventional Commits；PR 写清改动和验证结果。

<details>
<summary>提交前检查</summary>

```bash
python3 tools/skill_audit.py
python3 tools/check_skill_routes.py
python3 tools/check_host_policy.py
tools/run_doc_guard_ci.sh --skip-install
npx skills add . --list
```

CI 还会运行 fixture 回归；完整定义以 `.github/workflows/` 为准。

</details>

## 维护与评测

自动化检查与人工判断的边界见 [技能治理](docs/skill-governance.md)。`trace-evals/` 保存 Lora 路由的盲测夹具和结果；技能内部的 `evals/` 负责各自技能。

## 来源与许可证

集合元数据与自有技能以 MIT 发布，见 [LICENSE](LICENSE)。第三方技能可能携带自己的许可证或上游归属，以对应技能目录中的 `LICENSE` 为准；完整来源汇总见 [NOTICE 文件](NOTICE)。`oil-ui` 和 `oil-frontend` 是上游镜像，`oil-ux` 和 `oil-motion-effect` 由 oil-ui 同步，规则见 [AGENTS.md](AGENTS.md)。
