# 工程原则索引

本文件按场景选择原则，不预载全部 leaf。主文件的常驻触发负责高频规则；本文件覆盖全部 24 个原则。应用时完整读取对应 skill，并在决定改变处引用。

| 场景 | 读取 | 改变什么 |
|---|---|---|
| 加抽象、层、配置或信号传递 | `skill:principle-laziness-protocol` | 先删死代码和单调用者包装，缩小 diff。 |
| 写逻辑前没有数据形状 | `skill:principle-foundational-thinking` | 定核心类型、对象关系、共享状态和实施顺序。 |
| 新需求进入旧设计 | `skill:principle-redesign-from-first-principles` | 按当前需求重画目标，再写迁移顺序。 |
| 同一前提下连续失败 | `skill:principle-attack-the-premise` | 直接检验共用前提，不继续修补。 |
| 准备新增、重写或重构 | `skill:principle-subtract-before-you-add` | 先移除死重量，再构建。 |
| 代码或文档难追踪 | `skill:principle-minimize-reader-load` | 减少层级、隐藏状态和阅读跳转。 |
| 多阶段重写或迁移 | `skill:principle-outcome-oriented-execution` | 每阶段可验收，向目标架构收敛。 |
| 产品、UX 或功能取舍 | `skill:principle-experience-first` | 以真实用户任务而非实现便利决定。 |
| 无先例的交互或架构 | `skill:principle-exhaust-the-design-space` | 用 2–3 个候选和同一判据比较。 |
| 重复手工分析、迁移或检查 | `skill:principle-build-the-lever` | 建可复跑工具，让审查者能重跑。 |
| 有状态逻辑或重复形状假设 | `skill:principle-model-the-domain` | 用状态机、类型、注册表或 reducer 表达领域。 |
| 外部输入、框架适配或错误处理 | `skill:principle-boundary-discipline` | 边界解析，内部信任，业务逻辑保持纯。 |
| 设计类型或签名 | `skill:principle-type-system-discipline` | 让非法状态不可表达。 |
| 重试、恢复或生命周期命令 | `skill:principle-make-operations-idempotent` | 重跑收敛到同一终态。 |
| 新内部 API 取代旧 API | `skill:principle-migrate-callers-then-delete-legacy-apis` | 同一波迁移全部调用方并删除旧 API。 |
| 并行参与者可能写同一对象 | `skill:principle-separate-before-serializing-shared-state` | 先拆所有权，实际共享才串行。 |
| 声明完成 | `skill:principle-prove-it-works` | 操作真实工件，不用代理指标替代。 |
| 排查根因 | `skill:principle-fix-root-causes` | 修首个错误点；合法状态才需要守卫。 |
| 多步工作或类似修改 | `skill:principle-sequence-verifiable-units` | 拆成各自可运行、可验收的小单元。 |
| 写、改或保留测试 | `skill:principle-test-behavior-not-implementation` | 断言用户可观察行为。 |
| 测量、报告或依据数字行动 | `skill:principle-explain-the-number` | 找限制器，排除测到别的工作，报告噪声。 |
| 上下文将满或输出很大 | `skill:principle-guard-the-context-window` | 批量工作交给 worker，主线程保留证据指针。 |
| 可逆工作想询问用户 | `skill:principle-never-block-on-the-human` | 授权内先做；产品方向和不可逆动作仍由用户决定。 |
| 同一指引第二次写下 | `skill:principle-encode-lessons-in-structure` | 在最高有效层修：架构、类型、运行时、lint、测试、CI。 |

执行流程见 `lora-mode/playbooks/`，委派见 `references/worker-contract.md`。

来源：Cursor Plugins pstack `c1a4e9f5775f9230341c4863b8cbf2be90d668d8` 的 24 个 `principle-*`，MIT。
