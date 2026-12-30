# 工程原则索引

用户点名 `skill:lora-mode` 后，做工程决策前按下表选择原则。找到适用场景时，加载 `skill:engineering-principles`，从[场景表](../../engineering-principles/SKILL.md#按当前决定选原则)只读对应文件。阶段或证据变化时补读新适用的原则。只改文案、格式或回答简单事实时跳过。

## 规划与方案选择

| 场景 | 读哪条原则 | 先做什么 |
|---|---|---|
| 取舍功能或交互 | `experience-first` | 比较使用者完成同一任务的难度 |
| 交互或架构没有先例 | `exhaust-the-design-space` | 用同一标准比较候选方案 |
| 在已有设计中加入新需求 | `redesign-from-first-principles` | 假设起初就有这个需求，重新确定目标设计 |
| 规划分阶段重写或迁移 | `outcome-oriented-execution` | 定义最终状态和各阶段的验收条件 |
| 拆分多步工作或一批相似改动 | `sequence-verifiable-units` | 确保每一步都能单独验证 |

## 数据、接口与并发

跨模块或公开契约先用 `skill:architecture-design` 比较边界。按当前模块的语言、类型、构造方式、运行时校验和测试工具落实约束。只有 TypeScript 模块加读 [TypeScript 专项](../../engineering-principles/references/typescript.md)。

| 场景 | 读哪条原则 | 先做什么 |
|---|---|---|
| 定数据结构 | `data-before-logic` | 确认数据归属和最常见的读写方式 |
| 写类型或函数签名 | `type-system-discipline` | 区分不能混用的值，排除非法组合 |
| 设计业务状态 | `model-the-domain` | 列出合法转换和拒绝非法转换的方式 |
| 接收外部输入、适配框架或处理错误 | `boundary-discipline` | 确定在哪一层解析和校验，内部能信任哪些数据 |
| 设计重试、恢复或启停操作 | `make-operations-idempotent` | 核对重复执行和中断后重跑的结果与副作用 |
| 多方可能写入同一对象 | `separate-before-serializing-shared-state` | 先拆开独立写入，确实需要共享时再串行处理 |
| 替换内部接口 | `migrate-callers-then-delete-legacy-apis` | 找出并迁移全部调用方，再按授权移除旧接口 |

## 编码与任务推进

| 场景 | 读哪条原则 | 先做什么 |
|---|---|---|
| 新增功能、重写或重构 | `subtract-before-you-add` | 明确必须保留的行为，找出可以去掉的复杂度 |
| 准备增加抽象层、配置或信号传递 | `laziness-protocol` | 检查能否把判断集中到一处，省掉新增机制 |
| 代码或文档难以追踪 | `minimize-reader-load` | 减少读者追查数据来源和修改位置时的跳转 |
| 重犯同一错误或再次写下相同提醒 | `encode-lessons-in-structure` | 找出能防止重犯的设计或约束 |
| 重复手工分析、迁移或检查 | `build-the-lever` | 试用项目已有命令 |
| 输出过大或上下文快用完 | `guard-the-context-window` | 限定当前步骤需要的文件和证据 |
| 准备暂停并请用户决定 | `never-block-on-the-human` | 先做已获授权的可逆工作。涉及产品方向、权限或不可逆操作时仍须确认。 |

## 排错与验证

| 场景 | 读哪条原则 | 先做什么 |
|---|---|---|
| 排查故障 | `fix-root-causes` | 复现问题，定位系统最早偏离预期的那一步 |
| 基于同一前提的两次修复都没通过同一项检查 | `attack-the-premise` | 下次修改前写出并直接检验这个共同前提 |
| 写、改或决定是否保留测试 | `test-behavior-not-implementation` | 确认调用方能观察到的结果 |
| 测量、报告指标或据此决策 | `explain-the-number` | 核实测量对象、限制因素和波动范围 |
| 声明完成前 | `prove-it-works` | 从真实入口验证结果，标明未验证的部分 |

来源：Cursor Plugins pstack `c1a4e9f5775f9230341c4863b8cbf2be90d668d8` 的 24 个 `principle-*` 与 `typescript-best-practices`，MIT。
