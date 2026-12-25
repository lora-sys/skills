---
doc_type: markdown
id: EVAL-PSTACK-UPSTREAM-SYNC-20261225
owner: lora-sys
status: active
---

# Pstack 上游对齐审计（2026-12-25）

## 范围与基线

- 本地仓库：`lora-sys/skills`，基线 `main` `335966f`，任务分支 `lora-sys/pstack-upstream-sync`。
- 权威上游：`https://github.com/cursor/plugins` 的 `pstack/` 目录，默认分支 `main`，审计时 HEAD `3f7f415a493a0d5d42c8a178469f0146e8e7f6a1`（`pstack` 版本 `0.15.51`，对应 commit `aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`）。
- 导入所用镜像：`https://github.com/backnotprop/pstack`，默认分支 `main`，审计时 HEAD `8b6f0a1f7f2bb11009816b76701f03ed5ebb56c7`；其 `origin/upstream` 分支 `68ba1e138bb080c90dfc3b6dd2805e80ea559bdf` 记录 `cursor/plugins/pstack @ aa9d1df`。
- 覆盖清单原 pin：`c1a4e9f5775f9230341c4863b8cbf2be90d668d8`（镜像 main，2026-12-10）。
- 只读核对：`cursor/plugins` 的 `pstack/` 与镜像 `origin/upstream` 分支逐文件比较，643 个文件、0 处差异；镜像 main 自原 pin 以来变更 7 个文件（不含 `SYNC-LOG.md`）。

## 映射结果

上游 60 个技能目录，本地迁入 59 个，`poteto-mode` 排除。按技能统计：

| 类别 | 技能数 | 说明 |
|---|---:|---|
| missing | 0 | 上游目录都有本地落点。 |
| upstream newer | 1 | `setup-pstack` → `setup-lora-skills`；只有 `SKILL.md` 在上游有更新，本地也做了改写。 |
| locally customized | 58 | 每个已迁入技能的 `SKILL.md` 都含 Lora runtime overrides；另有 7 个 `agents/openai.yaml` 和 `statechart` 脚本/测试为本地改动。 |
| aligned | 0 | 技能级没有完全未改动的目录；文件级见下。 |
| not applicable | 1 | `poteto-mode` 明确排除，流程由 `lora-mode` 承担。 |

文件级统计覆盖 59 个已迁入技能：上游共 623 个文件，本地 0 缺失；541 个与上游 HEAD 相同，81 个为本地有意修改，1 个上游更新（`setup-pstack/SKILL.md`）。另有 65 个本地附加文件（各技能 `LICENSE`、`agents/openai.yaml`、`assets/lora-preload.md`、`statechart` 测试等）。逐文件哈希见 [`docs/pstack-skill-coverage.json`](../docs/pstack-skill-coverage.json)。

## 上游差异与处置

自 `c1a4e9f` 到镜像 main `8b6f0a1`，除 `SYNC-LOG.md` 外变更如下：

| 上游路径 | 变更摘要 | 处置 | 原因 |
|---|---|---|---|
| `skills/setup-pstack/SKILL.md` | 新增“Model values outside Cursor”，把 Cursor slug 映射为其他宿主工具接受的 model/effort 值，并写入宿主配置。 | 未迁入 | 与 Lora 模型策略冲突：`setup-lora-skills` 只检查或安装技能入口，不写模型默认值、推理等级或子代理模型；模型配置保留在宿主现有配置中。 |
| `skills/poteto-mode/SKILL.md` | 增加 Hermes 映射与模型翻译说明。 | 未迁入 | `poteto-mode` 排除；对应流程由 `lora-mode` 承担，`host-adapters.md` 已规定 Cursor 模型 slug 不直接传给其他宿主。 |
| `agents/poteto-agent.md` | 删除 Cursor 模型 slug 的默认说明。 | 不适用 | 本地不迁入 `poteto-agent`，委派契约使用 `lora-mode/references/worker-contract.md`。 |
| `docs/harness/hermes.md` | 新增 Hermes Agent 宿主映射（工具、子代理字段、模型、路径）。 | 未迁入 | Lora 当前支持 Claude Code、Codex、OpenCode、Cursor；Hermes 未经实测，且文档包含 pstack 模型配置流程。 |
| `docs/harness/antigravity.md` | 调整 `poteto-agent` 的安装说明。 | 不适用 | 本地不维护 Antigravity 宿主适配文档，`poteto-agent` 未迁入。 |
| `README.md`、`mirror-assets/*` | 镜像仓库头部与同步说明。 | 不适用 | 本地仓库维护自己的 README、NOTICE 和资产。 |

## 本地保留的定制

- 59 个已迁入技能的 `SKILL.md` 都保留 Lora runtime overrides：权限、模型、成本、推理等级、审查预算、提交与发布规则以 Lora 为准，不复制上游模型 slug 与默认配置。
- `bro`、`create-formal-verification-skill`、`in-your-own-words`、`reframe`、`sharpen`、`statechart`、`unslop` 的 `agents/openai.yaml` 保留显式调用策略。
- `statechart` 保留 Lean 4 证明审计入口、TLA+ 限制、进程清理与对应脚本/测试。
- `setup-lora-skills` 保留“不写模型配置”的本地改写。

## 更新项

- `docs/pstack-skill-coverage.json`：`commit` 更新为 `8b6f0a1...`；`setup-pstack/SKILL.md` 的 `upstream_sha256` 更新为 `7224b8d...`；本地文件哈希未变。
- `docs/pstack-skill-coverage.md`：更新上游 commit 与镜像/权威上游说明，增加本次审计链接。
- `NOTICE`：把 pstack 归属改为 `cursor/plugins/pstack`（镜像 `backnotprop/pstack`）并记录审计 pin。
- `skills/lora-mode/references/formal-verification.md`：修正两个上游链接与 commit 标注（原链接使用 `cursor/plugins` 路径拼镜像 commit，返回 404）。
- `trace-evals/doc-guard-legacy.json`：重新生成，只新增 `skills/oil-ui/references/goal-directives.md` 一项；该文件在 `335966f` 已存在且缺少 frontmatter，属于本次之前就有的 backlog 漂移。
- 未新增或删除技能，`docs/skills-catalog.md`、路由矩阵、`trace-evals/skill-test-map.json`、`skills-lock.json` 不需要变化。

## 验证

2026-12-25 在 `lora-sys/pstack-upstream-sync` 工作树运行 README 提交前检查，全部退出码 0：

| 检查 | 结果 |
|---|---|
| `python3 tools/skill_audit.py` | 0 error, 0 warning |
| `python3 tools/check_host_policy.py` | 0 error |
| `python3 tools/check_pstack_coverage.py` | 0 error |
| `python3 tools/check_skill_routes.py` | 0 error |
| `python3 tools/agent_text_inventory.py --check` | 0 unclassified（521 files） |
| `python3 tools/ablation_prereg.py --check` | pre-registration valid |
| `python3 tools/check_doc_references.py` | 0 issue |
| `python3 tools/sync_oil_companions.py` | oil-ux、oil-motion-effect 均通过 |
| `python3 tools/sync_ai_style_catalog.py --check` | in sync |
| `python3 tools/generate_ai_tone_corpora.py --check --output-dir trace-evals/ai-tone/synthetic` | PASS，holdout sha256 `a054e2dd...` |
| `python3 tools/ai_tone_benchmark.py`（默认、dev、holdout、adversarial） | 4 次均 PASS |
| `python3 tools/skill_test_map.py --check` | 0 error |
| `python3 -m unittest discover -s tools -p 'test_*.py'` | 193 tests OK |
| `tools/run_doc_guard_ci.sh --skip-install` | rc=0，0 findings（doc-guard tests 59、doc-studio tests 24 OK） |
| `npx skills add . --list` | rc=0，发现 89 个技能 |

doc-guard 运行前按技能说明执行 `npm ci --prefix skills/doc-studio` 和 `(cd skills/doc-studio && vale sync)`，补齐 markdownlint-cli2 与 Vale styles。
