---
name: council
description: 用户明确要求 council、跨模型评审或对抗审查（interrogate、adversarial review、challenge this、找盲点、stress test）时收集独立只读意见或用多个对手击破改动，只保留经运行证明的发现；常规审查走 code-review 或 review-loop。
disable-model-invocation: true
---

# Council

只在用户明确要求 council、多模型评审或对抗审查时启动。普通代码审查继续走 `code-review` 或 `review-loop`，不要自动增加跨 provider 调用。

## 运行评审

1. 先处理已知问题并运行适用检查，再给评审者当前实现。若用户要放弃现有实现探索新方案，不必修补将被替换的代码。
2. 在 T3 Code 调用 `orchestrator_capabilities`，从三个不同且可运行的 provider 各选一个模型。用当前能力列表选择模型，不猜模型 ID、价格或可用性；若模型提供 reasoning effort 选项，默认用 `high`。若不能获得三个不同 provider，报告限制，不用同一 provider 的多个模型冒充。
3. 用 `delegate_task` 的 `role: "review"`、`mode: "async"`，并行启动三个评审者。为他们提供相同的用户目标、相关上下文、diff 和检查结果。代码审查请求每位评审者都给出 10 分制评分；未返回评分时写 `no score`。评审者只读，不得修改文件、发评论、创建 PR 或启动其他 Agent。
4. 用稳定 ID 汇总 findings。主 Agent 逐项对照代码和运行证据核实；不因模型数量或一致意见降低证据标准。过滤重复、纯偏好和超出目标的建议。
5. 只修复经核实且属于目标范围的问题。修复后重新运行受影响检查，再发起下一轮。最多三轮；只有安全、权限、数据丢失或状态/并发问题仍有具体证据时，才可按 lora-mode 的 review 预算延长。模型意见不一致时记录双方证据，不为追求一致而扩大范围。
6. T3 子任务完成时遵循事件唤醒机制，不轮询或启动 sleep 循环。无法访问指定 provider、评审无回复或任务失败都不算通过。

## 对抗审查

用户要求 interrogate、adversarial review、challenge this、stress test、找盲点或 tear this apart 时，按以下对抗流程执行；常规代码审查走 `skill:code-review`，多轮迭代走 `skill:review-loop`。对手只尝试击破改动或设计，只有经运行证明的发现才保留；只报告，不应用修复。

### 界定范围

范围以用户点名为准；否则取当前分支相对 merge base 经工作树到当前改动的 diff。用 `skill:in-your-own-words` 根据用户消息、commit 和 PR 描述写出意图；意图不清时先问用户。

### 分派对手

按 `skill:arena` 的 Phase A 第 3–4 步和 Phase B 运行四个对手，把 arena 的 `interrogate reviewers` 行视为 `arena runners`。把范围内的未提交改动复制到每个工作树；每个对手用通用子代理启动。用范围、意图和下面的任务书替代 arena 的 task 与 rationale：

> 击破这个改动。每个发现都必须用针对真实代码的运行证明，例如失败测试、复现脚本或显示错误行为的命令输出。设计或计划则运行原型或探测当前工作树。复现留在自己的工作树。每个发现报告标题、精确命令、命令输出和意图要求的输出。没有运行过的不要报告。风格、命名、结构以及需要未来改动才成立的风险一律不报。没有发现是有效结果。

### 核实发现

按 arena Phase F 重跑每条发现的命令。只有输出显示失败且失败破坏意图时才保留；其余丢弃；相同根因的合并。跳过 arena Phases C、D、E；不同对手发现不同失败，结论保留所有已核实发现，而不是某个对手的清单。

### 对抗审查交付

- **Intent**：复述的意图。
- **Findings**：每条已核实发现的命令、输出、如何破坏意图及发现它的对手；没有则写 “no verified findings”。
- **Dropped**：每个对手丢弃的数量与原因。

## 交付

按轮列出每个 provider 的结果、评分（若提供）、修复与驳回的 findings、实际检查和未解决分歧。若结果属于 PR 流程，交给 lora-mode 的 PR playbook 决定是否写入 PR 正文。Council 本身不授权外部写入、推送、合并或部署。
