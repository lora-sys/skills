# AGENTS.md

本文件只记录本仓库特有、代价高且不能由代码直接表达的事实。通用工程规则写在全局配置中；可检查规则由 `tools/skill_audit.py` 与 CI 执行。

## 先读这里

- 权威源是 `lora-sys/skills`；安装目录只是副本。
- 修改技能后必须更新安装副本，并核对 Claude Code、Codex、OpenCode 和项目级入口。
- 不手动改 `oil-frontend`、`oil-ui`，不提交凭据、缓存、测试截图或临时产物。
- 审计失败就修复，不放宽阈值。未获要求不提交、不推送。
- 文档改动先走 `doc-studio`，定稿前运行 `doc-guard` 和成熟工具审计。

## 1. 事实来源与安装

- `lora-sys/skills` 是所有技能的权威事实来源。`~/.agents/skills/`、`~/.codex/skills/` 等只是安装副本。
- 仓库修改完成后，用 `npx skills add . --skill <name>` 或全局安装覆盖本机副本。
- 外部会话调试过安装副本时，先 `diff -rq` 对照仓库，确认后回写并提交。
- 安装完成的判定：
  - `~/.claude/skills/<name>` 存在，且 Claude Code 技能列表可见。
  - `npx skills list --global --agent codex` 能看到该技能。
  - `~/.config/opencode/skills/<name>` 可解析。
  - 项目级 `.claude/skills/<name>` 存在时同样核对。
- 项目级链接必须指向可解析目标，例如 `~/.agents/skills/<name>`。不要照抄全局入口的 `../../.agents/...`。用 `cat <link>/SKILL.md >/dev/null` 验证；`.claude/` 已被忽略，不提交链接。
- `npx skills add ... --global` 可能用远端版本覆盖共享副本。安装后重跑漂移检测；必要时用仓库整目录覆盖回来，再核对全部入口。

## 2. 目录与元数据

```text
skills/<skill-name>/SKILL.md
skills/<skill-name>/{scripts,references,templates,assets,evals}/
trace-evals/
tools/
```

- 新增或修改后运行：

```bash
python3 tools/skill_audit.py
python3 -m unittest discover -s tools -p 'test_*.py' -v
npx skills add . --list
```

审计失败时修复代码或策略，不放宽阈值，不跳过失败。

## 3. 护栏

- 禁止手动修改 `skills/oil-frontend/` 与 `skills/oil-ui/`。它们由 `.github/workflows/sync-oil.yml` 从上游每日同步。
- 禁止提交凭据、私有部署链接、个人敏感信息、缓存、`.DS_Store`、测试截图或临时导出产物。
- 禁止伪造测试结果。未运行的检查不得写成通过；受阻时记录原因和状态。
- 破坏性或不可逆操作须先获用户确认；版本受控文件、分支、非衍生数据、生产配置与强推不在豁免范围。含糊类别先列全部候选，由用户圈定；临时产物和构建缓存清理除外，收尾列出。
- 未获用户要求，不提交或推送本仓库改动。

## 4. 漂移检测

```bash
for root in "$HOME/.agents/skills" "$HOME/.codex/skills" "$HOME/.config/opencode/skills"; do
  for s in skills/*/; do
    name=$(basename "$s")
    [ -f "$root/$name/SKILL.md" ] || continue
    (cd "$s" && git ls-files) | while IFS= read -r file; do
      cmp -s "$s/$file" "$root/$name/$file" || echo "DRIFT: $root/$name/$file"
    done
  done
done
```

`$HOME/.claude/skills` 链接到 `$HOME/.agents/skills`，由第一条覆盖。安装副本独有的本地记录不算漂移（lora-mode 台账已迁至 `~/.local/state/lora-mode/USAGE.md`，不写入仓库与安装副本）。查看内容差异：`diff -u "skills/<name>/<file>" "$HOME/.agents/skills/<name>/<file>"`。安装后必须重跑本检查；`diff -rq` 只用于发现额外的本地文件。

`lora-mode` 的路由、权限或行为规则变化时，按 `trace-evals/test-plan.md` 运行相关 case。不得修改 held-out 题目。

## 5. 写作与改动

- 英文技术文档、PR/Issue 和工程审查意见必须通过 `engineering-writing` 的 6 项检查中至少 5 项。中文文档遵循同等简明、直接原则。
- 使用 `unslop` 原则。删除套话，保留事实、证据和限制。
- 只改任务相关范围，不顺手调整格式、缩进或注释。
- 提交信息使用 Conventional Commits，如 `feat(<skill>): add ...`、`fix(<skill>): correct ...`。

## 6. 验证证据

- UI 或桌面改动必须启动真实应用并操作。单元测试不等于验收。
- 动效与多步交互录屏；静态界面覆盖窄屏与宽屏。
- 用 `file-upload` 上传验证媒体，默认 `--retention temp`。不要上传密钥或私有数据。
- 用 `file-pr` 将真实链接和结果写入 PR 的 `Evidence` 段。截图用 `![alt](url)` 内嵌，每个改动单独一组大图，不放进表格。
- 远程视频写可点击链接，不声称可内联播放。
- 上传失败时写「未上传：<原因>」。`UPLOAD_TOKEN`、`R2_*` 只存环境变量或 Secret。
