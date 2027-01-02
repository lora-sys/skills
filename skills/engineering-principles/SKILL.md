---
name: engineering-principles
description: 按数据结构、类型与签名、业务状态、接口边界、重构和测试等场景选用 24 条跨语言工程原则。TypeScript 项目另有专用实践与示例。
disable-model-invocation: true
---
## Lora runtime overrides

- Follow the current user request and this skill. When the user explicitly invokes `skill:lora-mode`, its opening restatement, routing, permissions, and completion contract also applies and overrides conflicting upstream defaults.
- Use the current host model, cost, reasoning, review budget, and subagent-model configuration. Do not copy Pstack model slugs or defaults.
- Map Cursor tools and paths through the host adapter table in `../lora-mode/references/host-adapters.md`. Do not commit, push, publish, deploy, or delete without the authorization the user requires.

# Engineering principles

单独点名时直接选用下表，不启动 `skill:lora-mode`。只读当前决策需要的原则，在影响选择时说明理由。机械改字和格式调整不需要工程设计。

## 按项目语言落实原则

先核对项目的语言、版本、现有类型和校验方式。24 条原则适用于不同语言；只有 TypeScript 代码才读 TypeScript 专项。混合项目按当前模块选择，不把一种语言的语法当成通用要求。

例如，同一笔支付不能既成功又失败。先列出允许的状态和转换，再用项目已有的机制约束它们：Rust 可用带数据的枚举，Go 可用私有字段和校验构造函数，Python 可用带类型标注的数据类和入口校验。编译器不能排除的组合，用运行时检查和反例测试验证。

## 按当前决定选原则

| 场景 | 读取 | 改变什么 |
|---|---|---|
| 加抽象、层、配置或信号传递 | [`references/laziness-protocol.md`](references/laziness-protocol.md) | 先看能否集中判断，删掉死代码和单调用者包装。 |
| 设计或调整数据结构 | [`references/data-before-logic.md`](references/data-before-logic.md) | 先定数据归属和常用读写路径，再定核心类型、对象关系和共享状态。 |
| 新需求进入旧设计 | [`references/redesign-from-first-principles.md`](references/redesign-from-first-principles.md) | 按当前需求重画目标，再写迁移顺序。 |
| 基于同一前提的两次修复都没通过同一项检查 | [`references/attack-the-premise.md`](references/attack-the-premise.md) | 下次修改前，写出并直接检验共同前提。 |
| 准备新增、重写或重构 | [`references/subtract-before-you-add.md`](references/subtract-before-you-add.md) | 先明确必须保留的行为，再去掉多余逻辑。 |
| 代码或文档难追踪 | [降低阅读成本](references/minimize-reader-load.md) | 减少层级、隐藏状态和阅读跳转。 |
| 多阶段重写或迁移 | [`references/outcome-oriented-execution.md`](references/outcome-oriented-execution.md) | 定义最终状态及各阶段的验收条件。 |
| 产品、UX 或功能取舍 | [`references/experience-first.md`](references/experience-first.md) | 比较用户用各方案完成同一任务的难度。 |
| 无先例的交互或架构 | [`references/exhaust-the-design-space.md`](references/exhaust-the-design-space.md) | 用 2–3 个候选和同一判据比较。 |
| 重复手工分析、迁移或检查 | [`references/build-the-lever.md`](references/build-the-lever.md) | 复用已有命令，一次性脚本用完清理。 |
| 有状态逻辑或重复形状假设 | [`references/model-the-domain.md`](references/model-the-domain.md) | 列出合法转换及拒绝非法转换的方式，用状态机、类型、注册表或 reducer 表达。 |
| 外部输入、框架适配或错误处理 | [`references/boundary-discipline.md`](references/boundary-discipline.md) | 边界解析，内部信任，业务逻辑保持纯。 |
| 设计类型或签名 | [`references/type-system-discipline.md`](references/type-system-discipline.md) | 让非法状态不可表达。 |
| 重试、恢复或生命周期命令 | [`references/make-operations-idempotent.md`](references/make-operations-idempotent.md) | 核对副作用，确保重复执行和中断后重跑都达到同一终态。 |
| 新内部 API 取代旧 API | [`references/migrate-callers-then-delete-legacy-apis.md`](references/migrate-callers-then-delete-legacy-apis.md) | 在同一批改动里迁移全部调用方，再按授权删除旧 API。 |
| 并行参与者可能写同一对象 | [`references/separate-before-serializing-shared-state.md`](references/separate-before-serializing-shared-state.md) | 先拆所有权，实际共享才串行。 |
| 声明完成 | [`references/prove-it-works.md`](references/prove-it-works.md) | 从真实入口验证结果，标明未验证的部分。 |
| 排查根因 | [`references/fix-root-causes.md`](references/fix-root-causes.md) | 先复现，找出并修复最早偏离预期的位置。只为合法状态加守卫。 |
| 多步工作或类似修改 | [`references/sequence-verifiable-units.md`](references/sequence-verifiable-units.md) | 拆成各自可运行、可验收的小单元。 |
| 写、改或保留测试 | [按行为测试](references/test-behavior-not-implementation.md) | 先确认调用方可观察的结果，只补现有检查漏掉的具体行为错误。 |
| 测量、报告或依据数字行动 | [`references/explain-the-number.md`](references/explain-the-number.md) | 找限制器，排除测到别的工作，报告噪声。 |
| 上下文将满或输出很大 | [`references/guard-the-context-window.md`](references/guard-the-context-window.md) | 只读当前步骤需要的文件。获准委派时可拆分批量工作，主线程保留结论和证据位置。 |
| 可逆工作想询问用户 | [`references/never-block-on-the-human.md`](references/never-block-on-the-human.md) | 授权内先做；产品方向、权限和不可逆动作仍由用户决定。 |
| 重犯同一错误或再次写下相同提醒 | [`references/encode-lessons-in-structure.md`](references/encode-lessons-in-structure.md) | 优先改设计或已有约束，消除出错路径。 |
| TypeScript 类型、签名或模式 | [`references/typescript.md`](references/typescript.md) | 让非法状态不可表达；边界解析、内部信任。示例见 [`references/typescript-patterns.md`](references/typescript-patterns.md)。 |

执行流程见 `skill:lora-mode` 的 playbooks，委派见 [`worker-contract`](../lora-mode/references/worker-contract.md)。

来源：Cursor Plugins pstack `c1a4e9f5775f9230341c4863b8cbf2be90d668d8` 的 24 个 `principle-*` 与 `typescript-best-practices`，MIT。
