# issue-draft: 起草可执行的 Issue

适用于新建或整理 GitHub、GitLab Issue。分诊外部报告用 `playbooks/issue-triage.md`。

1. 区分 bug、功能和技术债。按 `references/change-impact.md` 核实报告和现状，把未复现、未知或待决定的事项标清楚。
2. 按 `skill:engineering-writing` 加载 `skill:why` 和 `skill:how`，用下面的结构写正文。保留仓库模板的必填项。只改某一段时保留其余准确内容。
3. 按 `skill:unslop` 和 `skill:doc-guard` 检查草稿。用户只要草稿就交付 Markdown，不调用写入接口。只有明确授权创建或更新时才提交，随后读回标题、正文和实际链接。

## 正文骨架

```markdown
## Why
谁在什么场景遇到什么阻碍？有什么证据表明它值得解决？

## How
给出触发条件或复现步骤，对照实际结果和期望结果。说明哪些已复现、哪些来自报告、哪些尚不清楚。

## Acceptance criteria
- [ ] 给定具体条件，执行一个动作后，应观察到什么结果？
```

若期望行为未定，写出需要确认的问题，不擅自制定验收条件。按需补充非目标、外部约束和证据链接。涉及实现的建议单独标为候选方案，不把猜测写成根因或承诺。
