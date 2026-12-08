<p align="center">
  <img src="./assets/readme/hero.jpg" width="100%" alt="Lora Skills，可安装、可复用的个人 Agent Skills 集合">
</p>

由 **lora-sys** 维护的个人 Agent Skills 集合。每个技能是一个包含 `SKILL.md` 的独立目录，可通过 [`skills`](https://github.com/vercel-labs/skills) CLI 安装到 Codex、Claude Code、Cursor 等工具。

## 安装

先列出本仓库可用技能：

```bash
npx skills add lora-sys/skills --list
```

安装一个技能到当前项目的 Codex：

```bash
npx skills add lora-sys/skills \
  --skill lora-mode \
  --agent codex
```

全局安装全部技能到 Codex：

```bash
npx skills add lora-sys/skills \
  --skill '*' \
  --agent codex \
  --global \
  --yes
```

`skills` 会把 Codex 的项目级技能安装到 `.agents/skills/`，或通过 `--global` 安装到 `~/.codex/skills/`。安装后可检查：

```bash
npx skills list --global --agent codex
```

## Skills

| Skill | 用途 | 适用场景 |
|---|---|---|
| [`lora-mode`](skills/lora-mode/) | 全流程工程路由器：按目标选路由，覆盖开发、Web 精修、调试、审查与 PR/Issue 生命周期 | 前后端研发、PR 接手与跟进、注释清理（no-comment/comment-review） |
| [`grill-me-with-docs`](skills/grill-me-with-docs/) | 对齐多份项目文档中的目标、决定、约束与验收，并写入 `context.md` | 用户要求先与开发 Agent 达成共识再实现 |
| [`review-loop`](skills/review-loop/) | 限轮数的独立代码审查循环，优先使用低成本模型，修复实质缺陷后再审 | 多轮独立复审、修复后复查 |
| [`code-review`](skills/code-review/) | 单轮独立代码审查：梳理范围、独立审查、核实汇总 | 代码审查、PR/分支 diff 审查（多轮走 `review-loop`） |
| [`modernize`](skills/modernize/) | 评估旧 PR 价值并给出 MODERNIZE、REWORK 或 CLOSE 建议 | 更新、rebase 或评估分叉已久的历史 PR |
| [`council`](skills/council/) | 并行收集三个独立 Provider 的只读评审意见并核实汇总分歧 | 明确要求跨模型评审或多方会诊 |
| [`leaving-pr-comments`](skills/leaving-pr-comments/) | 规范代表用户提交到 GitHub 的评论、回复与代理归属标识 | 撰写或发布 PR / Issue 评论与 review 回复 |
| [`file-upload`](skills/file-upload/) | 把截图、录屏和文件直传 Cloudflare R2，返回可进 PR 的公开链接 | lora-mode 证据上传、用户指定上传（密钥走环境变量） |
| [`create-formal-verification-skill`](skills/create-formal-verification-skill/) | 为高风险行为生成项目本地形式化验证模型与可复跑技能 | 并发、状态机、重试或常规测试难覆盖的协议与关键不变量 |
| [`maintain-formal-verification-skill`](skills/maintain-formal-verification-skill/) | 代码变更命中已有验证覆盖时，核对源码映射并维护模型 | 重构或修改已有形式化验证覆盖的代码 |
| [`statechart`](skills/statechart/) | 用 TLC 检查 TLA+ 状态机模型，输出最短违规路径与 Mermaid 状态图 | 状态迁移分析、协议检查、用状态路径解释 Bug |
| [`remote-dev`](skills/remote-dev/) | 在已配置的远端开发机执行依赖安装、测试与服务检查 | 明确要求远端验证或本地环境不具备运行条件 |
| [`engineering-writing`](skills/engineering-writing/) | 证据化工程写作规范，含英文 STE 启发式检查 | 起草或修改 PR / Issue 正文、技术文档与评审意见 |
| [`presentation-builder`](skills/presentation-builder/) | 创建与编辑 PPTD 项目，导出本地 PPTX 与图片 | 演示文稿、幻灯片、海报、信息图设计与生成 |
| [`generate-image`](skills/generate-image/) | 调用七牛云 Modelink（GPT Image 2 / Gemini）生成、编辑或合成位图 | 文生图、图像修改、风格迁移、海报插画与配图 |
| [`html-communication`](skills/html-communication/) | 通过 Postplan 发布或更新自包含 HTML 草稿并返回链接 | 在线分享 HTML 报告、教学页、交互图表或静态演示 |
| [`archify`](skills/archify/) | 架构、流程、时序等可探索的独立 HTML 图解 | 系统可视化、链路说明、架构排查 |
| [`github-gem-seeker`](skills/github-gem-seeker/) | 在 GitHub 检索高星成熟开源方案，避免重复造轮子 | 格式转换、媒体处理、爬虫、归档与 CLI 工具选型 |
| [`interactive-teaching-page`](skills/interactive-teaching-page/) | 生成自包含交互式教学 HTML 页面（故事叙事、内嵌 SVG、演示备注） | 技术知识点讲解、架构可视化与产品 Walkthrough |
| [`lora-visual`](skills/lora-visual/) | 生成统一风格的解释图与透明背景角色插画 | 概念图、架构图、对比图、Hero 插图与素材制作 |
| [`unslop`](skills/unslop/) | 去除文本中的 AI 套话与冗余表达，还原直接自然的人类文风 | 文案、说明、博客、技术内容和沟通文本润色 |
| [`video-publisher`](skills/video-publisher/) | 多平台视频草稿准备与上传自动化，发布前由人工确认 | 小红书、抖音、B 站、视频号的视频与文案草稿发布 |
| [`debug`](skills/debug/) | 先复现问题、验证原因，再最小修复，并按原操作流程确认结果 | Bug、报错、崩溃、测试失败、性能回退 |
| [`oil-frontend`](skills/oil-frontend/) | 前端工程实现规范：界面、交互、状态数据流与组件组织 | 前端功能实现、组件重构与代码级交互交付（不负责主视觉设计） |
| [`oil-ui`](skills/oil-ui/) | UI 视觉设计规范：设计方向探索、同屏多风格对比与视觉层级精修 | 新界面设计、风格探索、截图还原与视觉评审 |
| [`emil-design-eng`](skills/emil-design-eng/) | 组件完成后的交互、动效与视觉细节精修 | Web 页面或组件的交互审查与动效打磨 |

## Codex 安装提示词

将下面这段提示词粘贴到 Codex 中，即可让它安装所有 Lora Skills：

```text
请通过 Skills CLI 将 lora-sys/skills 中的全部技能全局安装到 Codex。
执行：
npx skills add lora-sys/skills --skill '*' --agent codex --global --yes

完成后执行：
npx skills list --global --agent codex

请列出已安装的技能名称；若某一步失败，请保留错误输出并说明需要的权限或依赖。不要修改其他项目文件。
```

也可直接使用仓库内的 [`docs/CODEX_INSTALL_PROMPT.md`](docs/CODEX_INSTALL_PROMPT.md)。

## 目录结构

```text
lora-skills/
├── README.md                      # 项目总体文档
├── AGENTS.md                      # AI Agent 行为规范与操作守则
├── LICENSE                        # 开源许可证
├── skills-lock.json               # Skills CLI 锁文件
├── docs/
│   └── CODEX_INSTALL_PROMPT.md    # Codex 安装提示词
├── skills/
│   └── <skill-name>/
│       ├── SKILL.md               # 技能核心指令（含 YAML Frontmatter）
│       └── optional scripts/, references/, assets/, templates/
└── trace-evals/
    └── lora-mode 历史轨迹盲测评估集
```

Skills CLI 会发现 `skills/<skill-name>/SKILL.md`。每个 `SKILL.md` 的目录名、frontmatter `name` 与安装时使用的 `--skill` 名称保持一致。

## 维护约定

仓库是所有技能的权威来源。安装、漂移检测、验证和同步规则见 [`AGENTS.md`](AGENTS.md)；自动化检查与人工判断的边界见 [`技能治理`](docs/skill-governance.md)。

```bash
python3 tools/skill_audit.py
python3 tools/agent_text_inventory.py --check
python3 tools/ablation_prereg.py --check
python3 -m unittest discover -s tools -p 'test_*.py' -v
npx skills add . --list
```

不要提交测试截图、临时构建产物、真实密钥或私有数据。带脚本的技能应在正文中说明执行边界和验证方法。


## Trace 评测集（trace-evals/）

`trace-evals/` 是从 T3 Code 历史线程轨迹 mined 出的盲测评估集，回归 lora-mode 的路由、权限与流程行为。与技能目录内的 `evals/` 分工：后者是干净会话盲测回归库，守技能自身；前者守「真实轨迹里犯过的错」。

- `lora-mode-trace-evals.md`：24 题评估集，每题含考察规则、历史出处、盲派发 prompt 与 Pass/Fail 判据
- `test-plan.md`：盲测方法（pi subagent 干净会话，加载 `SKILL.md` 全文加沙箱）与逐轮运行记录
- `final-report.md`：优化前后正确率、token、调用数对比
- `routing-cases.json`：R01–R06 匿名路由探针，discovery 与 execution 分臂记分
- `session-audit-20261206.md` / `.json`：本机会话只读基线；只有聚合、日期和哈希 ID，不含原始 prompt
- `agent-text-inventory.md` / `.json`：agent-facing 文本清单、策略归属、字节预算与 enforcement 候选
- `routing-baseline.md` / `.json`：R01–R06 的 discovery 与 execution 基线；安装副本不含 `evals/`
- `ablation-preregistration.json` / `.sha256`：付费 A/B/C 消融的冻结方案、arm 调度 seed 与阻断条件
- 消融干跑：`python3 tools/context_ablation.py --dry-run` 只输出冻结调度与阻断原因，不调用模型
- `fixtures/`：源码夹具与 git 夹具构建配方

修改 lora-mode 后按 `test-plan.md` 跑对应题目；held-out 6 题（Q03/Q08/Q10/Q15/Q17/Q24）不参与优化迭代，只在终验时首跑，用于识别过拟合。

## 来源与许可证

本仓库的集合元数据与自有技能以 MIT 许可证发布。技能可能携带自己的许可证或上游归属，使用时应以对应技能目录中的 `LICENSE` 为准。第三方来源汇总见仓库根目录 [`NOTICE`](NOTICE)。

| Skill | 来源与归属 |
|---|---|
| `interactive-teaching-page` | lora-sys 创建，MIT；原始许可文件保留于技能目录。 |
| `lora-visual` | 改编自 [oil-oil/oil-visual](https://github.com/oil-oil/oil-visual)，MIT；上游版权与许可见技能目录内的 `THIRD_PARTY_NOTICES.md`。 |
| `unslop` | 源自 [Cursor Plugins pstack/unslop](https://github.com/cursor/plugins/tree/main/pstack/skills/unslop)，作者 Lauren Tan，MIT；上游许可文件保留于技能目录。 |
| `lora-mode` | lora-sys 维护；接手与审查方法参考 [t3dotgg/tstack takeover](https://github.com/t3dotgg/tstack/blob/main/skills/takeover/SKILL.md) 与 [backnotprop/pstack](https://github.com/backnotprop/pstack)，按本仓库流程改写。 |
| `modernize` / `council` / `leaving-pr-comments` | 改编自 [t3dotgg/tstack](https://github.com/t3dotgg/tstack/tree/1085050f3baed1ac724caa4a8166145fb2ac88af/skills)，MIT；流程按本仓库规则改写。 |
| 其余技能 | 由 lora-sys 策展并作为本个人工作流集合的一部分维护。 |
| `generate-image` | lora-sys 创建，MIT；改编自 [K-Dense-AI/claude-scientific-writer](https://github.com/K-Dense-AI/claude-scientific-writer)，后端换为七牛云 Modelink。 |
| `presentation-builder` | lora-sys 创建，MIT；基于 PPTD 格式 + 浏览器端 WASM PPTX 写入器。 |
| `video-publisher` | 改编自 [oil-oil/video-publisher-skill](https://github.com/oil-oil/video-publisher-skill)，MIT；上游版权与许可见技能目录内的 `LICENSE`。 |
| `create-formal-verification-skill` / `statechart` | 源自 [pstack](https://github.com/cursor/plugins/tree/4dd1d05818d19792e7cd6e818f1667f95f7e1dbe/pstack/skills)，Lauren Tan，MIT；许可见各目录 `LICENSE`。 |
| `oil-frontend` | 源自 [oil-oil/oil-frontend](https://github.com/oil-oil/oil-frontend)，MIT；以镜像方式跟踪上游，每日自动同步。 |
| `oil-ui` | 源自 [oil-oil/oil-ui](https://github.com/oil-oil/oil-ui)，MIT；以镜像方式跟踪上游，每日自动同步。 |
| `debug` / `code-review` | 改编自 [NanmiCoder/ajiang-vibe-coding-skills](https://github.com/NanmiCoder/ajiang-vibe-coding-skills)，MIT；上游 `LICENSE` 保留于各技能目录。 |
| `archify` | tt-a1i (Archify)，MIT；见目录内 `LICENSE-MIT`。 |

修改技能后运行：

```bash
python3 tools/skill_audit.py
python3 tools/agent_text_inventory.py --check
python3 tools/ablation_prereg.py --check
python3 -m unittest discover -s tools -p 'test_*.py' -v
npx skills add . --list
```
