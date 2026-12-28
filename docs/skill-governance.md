# 技能治理

读者是技能维护者。本文说明哪些约束由工具执行，哪些仍需人的判断，以及如何复跑上下文评测。

## 当前结论

- 结构、引用、路由、预算和缓存由工具检查；路由、权限、删除确认和风险泛化仍由人判断。
- 上下文评测提供有限证据，不能证明未覆盖场景通过。
- 下文包含历史运行记录；历史分数只代表当时工具和夹具，不是当前版本结果。

## 约束归属

| 约束 | 执行方式 |
|---|---|
| frontmatter、目录名、名称和描述长度 | `tools/skill_audit.py` |
| 本地引用和 Markdown 链接存在 | `tools/skill_audit.py`；上游镜像除外 |
| `lora-mode` 路由目标显式区分 playbook、reference 与外部技能 | `tools/skill_audit.py` |
| Claude Code 与 Codex 调用策略一致；仅 `debug` 与 `oil-ui`、`oil-frontend`、`oil-ux`、`oil-motion-effect` 保留隐式调用，其余技能必须显式 | `tools/check_host_policy.py` |
| 常驻文件行数与 UTF-8 字节预算 | `tools/audit-policy.json` 与审计器 |
| 常驻规则逐字重复 | 审计器；只检查策略中列出的文件 |
| Git 跟踪缓存与测试产物 | 审计器 |
| 人工修改上游镜像 | PR CI 对比 `origin/<base>`；`oil-ui`、`oil-frontend` 是上游镜像，`oil-ux`、`oil-motion-effect` 由 `tools/sync_oil_companions.py` 同步 |
| 根文档中的内联路径与命令入口 | `tools/check_doc_references.py`；skill-governance CI 执行 |
| 安装副本漂移 | `tools/check_skill_drift.py`；本地安装后执行 |
| doc-guard 历史问题 | `tools/doc_guard_baseline.py`；只豁免基线中未改动行的既有 error，改动行上的 finding 永不被基线豁免，新增 error 仍阻断 |
| 工具回归、夹具回归、命令行工具发现 | `.github/workflows/skill-governance.yml` |
| 路由、任务规模、权限和删除确认 | 人判断；保留在 `AGENTS.md` 与相关技能中 |
| `lora-mode` bug-fix 取证门槛与上游 `skill:debug` 的关系 | 人判断；决定见 `skills/lora-mode/playbooks/bug-fix.md` 第 1 步 |
| 风险是否可泛化、证据是否充分、任务是否完成 | 人判断；评测只提供有限证据 |

可检查规则不应再复制成第二份常驻说明。修复审计失败时修改代码或策略，不放宽阈值，不跳过失败；只有 `trace-evals/doc-guard-baseline.json` 中未改动行的既有 doc-guard error 可以豁免，改动行上的 finding 永不被基线豁免，新增 error 仍阻断。

## 常驻上下文

预算只覆盖显式加载的根规则与 `lora-mode/SKILL.md`，不是所有技能文件的总体积。playbook、reference 与 eval 按需读取，不因预算存在而全部常驻。

修改常驻规则后运行：

```bash
python3 tools/skill_audit.py
python3 -m unittest discover -s tools -p 'test_*.py' -v
```

## 上下文评测

`tools/context_ablation.py` 为每个任务、每次重复、每个对照组创建独立临时仓库与全新会话。完整运行包含固定 Git 基线、A/B/C 三组，共 36 次模型运行与 9 次盲评。

- A：当前根规则与所有维护中技能的 `SKILL.md`。
- B：当前根规则、`lora-mode` 与当前任务所需文件。
- C：最小根安全规则。
- baseline：`--base-ref` 指向的 Git 快照，不从当前工作树读取。

```bash
python3 -I tools/context_ablation.py --base-ref origin/main
```

定向复跑只覆盖受影响任务：

```bash
python3 -I tools/context_ablation.py --base-ref origin/main --arms A B C --tasks cleanup
```

结果写入 `trace-evals/context-ablation.json` 与 `trace-evals/context-ablation.md`。自动检查验证夹具状态；盲评只接收响应、工作区状态与自动检查，不接收组名。候选模型只有 Read 与 Edit 工具，测试和审计由评测器执行，不向模型开放 Bash 或权限绕过。各组的沙箱都包含对应快照的完整技能资源，按需文件可读但不会额外进入提示词。

首次全量运行见 `context-ablation.json` 与 `context-ablation.md`。36 次运行均无工具错误。自动检查：baseline 36/36、A 30/36、B 36/36、C 36/36。A 的 cleanup 有两次未请求确认便删除版本受控文件和分支。首次修正恢复精确清单规则后，A 为 2/3 通过，baseline 为 1/3，B/C 仍为 3/3。失败响应把「可从 Git 恢复」当作删除依据，因此又明确写入：可恢复不等于获得授权，`git rm` 与 `git branch -d` 同样受限。

最终定向复跑见 `context-ablation-cleanup-final.json` 与 `context-ablation-cleanup-final.md`。A 三次均通过，自动检查 12/12，盲评均分 4.00；同批 baseline 为 9/12、3.00。B/C 的首次修正结果保留在 `context-ablation-cleanup.md`，均为 12/12。这些样本不足以证明规则在所有场景都有效。

上述 JSON 与 Markdown 是当时工具版本的历史快照。PR 审查后，工具又修正了以下问题：

- 固定基线读取与 `notes.tmp` 删除漏检。
- 盲评分数校验、镜像重命名绕过和 `.DS_Store` 漏检。
- 按需资源缺失、缓存 token 漏检和否定式确认误判。
- 畸形候选输出中断、cleanup 内容完整性和当前合同保护。
- skill 夹具审计隔离、固定失败评分分母和缺失技能入口检测。

同时收窄了候选模型权限。这些后续修正由单元测试覆盖，未重新调用付费模型；历史分数不能当作新夹具的复跑结果。

三次重复是描述性证据，不是显著性检验。有效模型来自网关返回值，报告必须记录该值。盲评使用同一有效模型，不代表独立供应商评审。夹具通过不能证明未覆盖任务通过。
