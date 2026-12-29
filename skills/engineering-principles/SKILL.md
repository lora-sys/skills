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
| 加抽象、层、配置或信号传递 | [`references/laziness-protocol.md`](references/laziness-protocol.md) | 先删死代码和单调用者包装，缩小 diff。 |
| 写逻辑前没有数据形状 | [`references/data-before-logic.md`](references/data-before-logic.md) | 定核心类型、对象关系、共享状态和实施顺序。 |
| 新需求进入旧设计 | [`references/redesign-from-first-principles.md`](references/redesign-from-first-principles.md) | 按当前需求重画目标，再写迁移顺序。 |
| 同一前提下连续失败 | [`references/attack-the-premise.md`](references/attack-the-premise.md) | 直接检验共用前提，不继续修补。 |
| 准备新增、重写或重构 | [`references/subtract-before-you-add.md`](references/subtract-before-you-add.md) | 先移除死重量，再构建。 |
| 代码或文档难追踪 | [降低阅读成本](references/minimize-reader-load.md) | 减少层级、隐藏状态和阅读跳转。 |
| 多阶段重写或迁移 | [`references/outcome-oriented-execution.md`](references/outcome-oriented-execution.md) | 每阶段可验收，向目标架构收敛。 |
| 产品、UX 或功能取舍 | [`references/experience-first.md`](references/experience-first.md) | 以真实用户任务而非实现便利决定。 |
| 无先例的交互或架构 | [`references/exhaust-the-design-space.md`](references/exhaust-the-design-space.md) | 用 2–3 个候选和同一判据比较。 |
| 重复手工分析、迁移或检查 | [`references/build-the-lever.md`](references/build-the-lever.md) | 建可复跑工具，让审查者能重跑。 |
| 有状态逻辑或重复形状假设 | [`references/model-the-domain.md`](references/model-the-domain.md) | 用状态机、类型、注册表或 reducer 表达领域。 |
| 外部输入、框架适配或错误处理 | [`references/boundary-discipline.md`](references/boundary-discipline.md) | 边界解析，内部信任，业务逻辑保持纯。 |
| 设计类型或签名 | [`references/type-system-discipline.md`](references/type-system-discipline.md) | 让非法状态不可表达。 |
| 重试、恢复或生命周期命令 | [`references/make-operations-idempotent.md`](references/make-operations-idempotent.md) | 重跑收敛到同一终态。 |
| 新内部 API 取代旧 API | [`references/migrate-callers-then-delete-legacy-apis.md`](references/migrate-callers-then-delete-legacy-apis.md) | 同一波迁移全部调用方并删除旧 API。 |
| 并行参与者可能写同一对象 | [`references/separate-before-serializing-shared-state.md`](references/separate-before-serializing-shared-state.md) | 先拆所有权，实际共享才串行。 |
| 声明完成 | [`references/prove-it-works.md`](references/prove-it-works.md) | 操作真实工件，不用代理指标替代。 |
| 排查根因 | [`references/fix-root-causes.md`](references/fix-root-causes.md) | 修首个错误点；合法状态才需要守卫。 |
| 多步工作或类似修改 | [`references/sequence-verifiable-units.md`](references/sequence-verifiable-units.md) | 拆成各自可运行、可验收的小单元。 |
| 写、改或保留测试 | [按行为测试](references/test-behavior-not-implementation.md) | 断言用户可观察行为。 |
| 测量、报告或依据数字行动 | [`references/explain-the-number.md`](references/explain-the-number.md) | 找限制器，排除测到别的工作，报告噪声。 |
| 上下文将满或输出很大 | [`references/guard-the-context-window.md`](references/guard-the-context-window.md) | 批量工作交给 worker，主线程保留证据指针。 |
| 可逆工作想询问用户 | [`references/never-block-on-the-human.md`](references/never-block-on-the-human.md) | 授权内先做；产品方向和不可逆动作仍由用户决定。 |
| 同一指引第二次写下 | [`references/encode-lessons-in-structure.md`](references/encode-lessons-in-structure.md) | 在最高有效层修：架构、类型、运行时、lint、测试、CI。 |
| TypeScript 类型、签名或模式 | [`references/typescript.md`](references/typescript.md) | 让非法状态不可表达；边界解析、内部信任。示例见 [`references/typescript-patterns.md`](references/typescript-patterns.md)。 |

执行流程见 `skill:lora-mode` 的 playbooks，委派见 [`worker-contract`](../lora-mode/references/worker-contract.md)。

来源：Cursor Plugins pstack `c1a4e9f5775f9230341c4863b8cbf2be90d668d8` 的 24 个 `principle-*` 与 `typescript-best-practices`，MIT。
