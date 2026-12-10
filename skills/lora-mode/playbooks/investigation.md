# investigation: 只读调查、技术选型、"这是怎么做到的"

> **适用**：只读调查、选型对比、机制解释；不改任何代码。**主导 skill**：无（平台子代理 + `skill:github-gem-seeker`）。

## 步骤

1. **定义问题。** 一句话问题 + 判定标准（"什么答案算够用"）；范围外问题明确排除。
2. **仓库内侦察。** 批量读文件、追线索。主线程可派一层 Explore 子代理，只要结论不要文件转储，决策留在主线程。当前已在子代理内时自行侦察并向上报告，不嵌套委派；无法派子代理时行内侦察，并在交付中注明。
3. **外部找方案与核实。** 用 `skill:github-gem-seeker` 比较成熟开源方案；版本和技术事实查官方文档。两者分开核实，不凭记忆。
4. **交叉验证。** 结论至少两个独立来源；冲突时标出分歧与各自证据。活进程问题转 `playbooks/runtime-forensics.md`，已有 trace/heap 转 `playbooks/trace-forensics.md`，明确区分已验证机制与最强假设。
5. **按证据交付。** 结论先行 + 证据清单（链接、文件:行号、命令输出）+ 建议（含"不必做"的建议）；全部只读，不改代码。架构审查时读取 `references/postplan-reports.md`，默认准备并发布 Postplan HTML 报告；上传前做敏感内容检查，无法判断哪些内容可公开时先不上传并完成安全的本地报告，再就公开范围提出具体澄清。普通短调查仍直接在对话中回答。

## 证据形态

来源链接、file:line 引用、真实命令输出；每个结论可溯源。

## 移交

调查结论要动手 → `playbooks/web-feature.md` / `playbooks/backend-feature.md` / `playbooks/bug-fix.md`；发现是 bug → `playbooks/bug-fix.md`。
