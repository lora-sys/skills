# 工程原则索引

用户点名 `skill:lora-mode` 后，做工程决策前加载 `skill:engineering-principles`，从[场景表](../../engineering-principles/SKILL.md#按当前决定选原则)选读对应文件。阶段或证据变化时补选。只改文案、格式或回答简单事实时跳过。

跨模块或公开契约先用 `skill:architecture-design` 比较边界。按当前模块的语言、类型、构造方式、运行时校验和测试工具落实约束。只有 TypeScript 模块加读 [TypeScript 专项](../../engineering-principles/references/typescript.md)。

性能取证、报告指标或据此决策时，读 [指标核验](../../engineering-principles/references/explain-the-number.md)。

来源：Cursor Plugins pstack `c1a4e9f5775f9230341c4863b8cbf2be90d668d8` 的 24 个 `principle-*` 与 `typescript-best-practices`，MIT。
