# 工程原则索引

用户已点名 `skill:lora-mode` 时，在做下列决定之前读取 `skill:engineering-principles`。按其[场景表](../../engineering-principles/SKILL.md)选择对应文件，不一次读完所有原则。跨模块或公开契约先用 `skill:architecture-design` 比较边界，再落实到具体代码。

| 到了哪一步 | 读哪条原则 | 要回答的问题 |
|---|---|---|
| 定数据结构 | `data-before-logic` | 谁拥有数据，最常见的读写是什么？ |
| 写类型或函数签名 | `type-system-discipline` | 哪些值不能混用，哪些组合不应该存在？只有 TypeScript 模块再读 `typescript.md`。 |
| 设计业务状态 | `model-the-domain` | 哪些转换合法，如何拒绝非法转换？ |
| 接收外部输入 | `boundary-discipline` | 在哪里解析和校验，内部能信任哪些数据？ |
| 重试或恢复 | `make-operations-idempotent` | 重复执行是否会产生额外副作用？ |
| 重构 | `subtract-before-you-add` | 哪些复杂度可以去掉，哪些行为必须保留？ |
| 写测试 | `test-behavior-not-implementation` | 调用方能观察到什么结果？ |

这些原则不限定语言。参考当前项目的类型、构造方式、运行时校验和测试工具。只改文案、格式或回答简单事实时跳过。

来源：Cursor Plugins pstack `c1a4e9f5775f9230341c4863b8cbf2be90d668d8` 的 24 个 `principle-*` 与 `typescript-best-practices`，MIT。
