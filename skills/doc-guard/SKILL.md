---
name: doc-guard
description: 核对仓库文档与原稿，检查事实、例外、必需章节、本地链接、Markdown、JSON、CSV 和文风。用于审稿或定稿检查，不起草、不代替所有者决策。
disable-model-invocation: true
---

# 文档检查

只审稿时，先给最影响读者判断的问题。每条写清**原句、依据、影响、最小改法**。找不到依据就标为待核实。没有发现问题时，说明核对过什么即可。

## 对照原文

1. 找出读者看完要做的决定或操作。检查结论是否好找，步骤能否照做，验收条件能否验证。
2. 对照用户要求、原稿和项目约定，逐项核对谁能做什么、条件、例外、数字和单位。分清观察结果、推测和承诺。来源冲突时列出分歧，按[文档契约](references/contracts.md)确认谁能裁决。
3. 只改用户授权的内容。改文风用 `skill:unslop`。新增需求、风险阈值或例外须先取得所有者确认。只改拼写或链接时，核实原意和目标路径即可。

例如，原稿写“仅管理员可以删除草稿”，改稿写“仅访客可以删除草稿”。两句都有“仅”和“可以”，脚本可能放行。审稿时应指出权限给错了人，建议恢复“管理员”。

## 运行检查

在目标项目中执行。把 `<doc-guard-dir>` 换成当前技能的绝对目录。首次使用按[安装说明](references/toolchain.md)准备依赖。

```bash
python3 "<doc-guard-dir>/scripts/check.py" --full --profile technical README.md
python3 "<doc-guard-dir>/scripts/check.py" --full --article-type prd --source notes.md draft.md
python3 "<doc-guard-dir>/scripts/check.py" --text "待检查的短文" --profile chat
```

- 定稿检查所有改动文档，CI 加 `--strict`，必需工具缺失时阻断。机器读取用 `--format json`，CI 注解用 `--format github`。`--no-prose` 只用于排查。
- 有原稿时加 `--source`，一次核对一份改稿。`--article-type` 支持 `prd`、`adr`、`plan`、`report`、`rules`，检查中英文章节、图片和原稿。不要拿改稿本身当原稿。
- 修复全部 `error`，逐条核对 `warning`，说明保留理由。改完重跑，报告检查范围、结果和未决问题。脚本无法证明主语、因果、意图和例外都保留了。

目录、字段、场景、术语白名单和输出格式见[文档契约](references/contracts.md)。规则来源见[上游说明](references/upstream.md)。维护规则或检查器时运行[回归测试清单](evals/manifest.json)，不放宽阈值。
