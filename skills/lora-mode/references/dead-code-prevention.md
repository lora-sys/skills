---
doc_type: markdown
id: DOC-LORA-MODE-DEAD-CODE-PREVENTION
owner: lora-sys
status: active
---

# 死代码预防

本文件是六条死代码预防规则的唯一权威正文。playbook、worker 契约和项目规则引用本文件，不复制规则；通用检查器位于仓库 `tools/`。

## 1. Pull Request 局部清理触发与完成定义

每个改动代码、配置、资源或文档的 PR 在声明 ready、请求合并或执行合并前触发局部清理。范围覆盖本次 diff 及其直接调用方、关联配置和资源引用，还包括受影响的测试与文档。项目结束、独立清理任务或用户笼统要求「清理」都不构成等待理由；全仓审计仅在用户明确要求时按 `playbooks/code-cleanup.md` 执行，且不替代局部清理。

完成定义 (DoD) 必须全部满足，并写入 PR Evidence 或 worker 交付证据：

- 替换链路完整：旧实现、调用方、辅助函数、配置项、测试和文档引用已在同一 PR 删除，公共路径只保留一条（规则 3）。
- diff 内没有新增死代码：未使用导出、依赖、资源、CSS 变量、不可达分支、纯转发包装、重复 helper、注释掉的代码和调试输出。
- 每个删除候选完成规则 2 的引用与运行路径核验；静态分析输出不能单独支持删除。
- 改动或新增测试满足规则 4，并在当前 head 有真实运行结果。
- 文档按规则 5 更新权威版本，并删除被取代内容。
- 无法立即删除的临时代码按规则 6 标注；缺少任一字段即阻断。

公开契约、数据迁移、兼容路径和动态加载入口按 `references/authorization.md` 先取得人工确认，不随局部清理自动删除。

## 2. 检测工具矩阵与候选证据

| 候选类型 | 检测方式（优先项目已有工具） | 静态结果的效力 |
|---|---|---|
| 未使用导出或符号 | 编译器/LSP 引用、代码图、未使用导出检查器（如 knip、ts-prune、ruff、vulture） | 仅候选；重导出、字符串键、反射和框架路由可漏报 |
| 未使用依赖 | 包管理器与未使用依赖检查器（如 knip、depcheck、pip-extra-reqs） | 仅候选；peer 依赖、可选依赖、动态 import 和插件入口可漏报 |
| 未使用资源 | 资源名在源码、配置、内容、模板和构建清单中的引用搜索 | 仅候选；运行时拼接路径与外部 CMS 可漏报 |
| 未使用 CSS 变量 | 定义位置与 `var()` 及其字符串引用搜索，含主题和行内样式 | 仅候选；运行时主题注入和第三方消费可漏报 |
| 重复 helper | 结构或名称相似扫描、代码图、人工对照调用方 | 仅候选；语义差异和边界行为需人工判断 |
| 调试和临时代码 | `python3 tools/check_temporary_code.py [paths...]`、调试语句搜索 | 机械定位；按规则 6 处理 |

- 静态分析、未引用报告和覆盖率都只产生候选。删除依据必须包含跨代码、配置、内容、模板、测试、文档和动态入口的引用核验，以及受影响入口或输入的复验结果。
- 候选记录使用 `tools/dead-code-candidates.schema.json`，运行 `python3 tools/dead_code_candidates.py <candidates.json>` 检查字段完整性。必填字段为 `id`、`kind`、`path`、`location`、`detector`（`tool`、`command`、`result`）、`evidence`（`search_scope`、`references`、`callers`、`dynamic_paths_checked`、`runtime_verification`）和 `status`。
- 证据不足或无法排除动态路径的项保持 `candidate` 或标为 `kept`。schema 校验通过只说明记录完整，不代表可删除；删除版本受控文件仍须按 `references/authorization.md` 取得确认。

## 3. 替换与删除的完成定义

替换实现在同一变更内完成，只有同时满足以下条件才算完成：

- 新实现经原入口和原输入可达，行为对照证据覆盖正常、失败和关键状态。
- 旧实现、旧调用方、只服务旧路径的 helper、测试、配置项、资源引用和文档引用全部删除。
- 公共路径只剩一条；旧名称、旧参数和旧配置没有未标注的兼容别名、包装层或双写分支。
- 兼容路径若必须暂时保留，按规则 6 标注并取得人工确认；不得用注释掉的代码、永久的 `legacy` 别名或「以后清理」代替删除。

## 4. 测试质量

测试断言用户可从公开接口观察的行为，遵循 `skill:engineering-principles` 的 test-behavior-not-implementation 原则。

- 禁止读取仓库源码文件（`.py`、`.js`、`.ts`、`.astro` 等）后断言其内容包含或等于某个字符串、子串或正则；禁止断言私有 helper 名称、内部调用顺序或源码快照。
- 例外是测试目标本身为生成器、配置或文本产物：生成结果、配置内容和文本内容就是产品。此类测试在测试函数或文件头写 `test-quality: allow <generator|config|text-artifact> - <reason>`（Python 用 `#`，JS/TS 用 `//`），原因必填。读取非代码配置、数据或文本产物不会被当成源码断言；对生成代码的断言需要标注 `generator`。
- 机械检查：`python3 tools/check_test_quality.py [paths...]` 扫描 Python 与 JS/TS 测试，报告读取源码并作字符串断言的测试及行号。
- 存量项目接入或清理范围不覆盖历史违规时，使用基线：`python3 tools/check_test_quality.py --write-baseline <path> [paths...]` 记录当前发现并退出 0；`--baseline <path>` 只对基线外的新发现退出 1，已解决项照常报告但不阻断。基线是版本化 JSON，顶层包含 `version`、`tool` 和 `findings`，每条记录包含 `fingerprint`、`path`、`code`、`source`、`count`。指纹由仓库相对路径、发现代码和规范化后的源码行文本计算，不含绝对路径和行号，纯行号移动不会产生新发现。基线缺失或格式错误时退出 2，不视为通过。
- 基线只记录已确认的历史债务，不得用来隐藏新违规，也不得为了让检查变绿而直接重写。只有修复存量发现，或在 PR 中明确记录并批准保留项时，才更新基线并审查其 diff。
- 检查器输出和基线记录都只是候选，不构成删除测试或放行违规的依据；需要豁免时按本节要求写 `test-quality: allow` 并说明理由。
- 改写方式：调用公开函数、命令行接口或组件并传入具体输入，断言返回值、状态、错误或外部效果；生成器测试先运行生成器再断言生成产物；配置测试通过加载器或公开 API 解析后断言生效值；文本测试断言渲染或导出的成品满足要求。

## 5. 文档权威边界

每个改动行为、视觉或交互的 PR 须按其权威文档归属更新或删除文档，完整归属表与生成、删除规则见 `references/document-authority.md`。可机械推导的文档必须由生成器产生，不手改；被取代的文档删除或标为历史，不保留两套并行权威。

## 6. 临时代码生命周期

临时代码包括调试输出、兼容层、feature flag 和一次性脚本。保留在版本控制中的临时项必须携带单行注释元数据：

```text
TEMP(<kind>) issue=<issue-ref>; expires=<YYYY-MM-DD>; delete-when=<observable condition>
```

- `<kind>` 取 `debug-output`、`compat-layer`、`feature-flag` 或 `one-off-script`。
- 标注写在相关代码的上一行或同一行注释；一次性脚本写在文件前 10 行的头部注释。
- `issue` 为可追踪的 Issue、PR 或工单（如 `#123`、`owner/repo#123`、链接）；`expires` 为绝对日期；`delete-when` 为可观察的删除条件。缺少、格式错误、过期或类型不匹配均失败。
- 续期须经 owner 批准并记录新的 issue 与到期日，不静默延长旧标注。
- 机械检查：`python3 tools/check_temporary_code.py [paths...] [--today YYYY-MM-DD]` 校验所有 `TEMP(...)` 标注，并报告未标注的调试语句（`breakpoint()`、`pdb.set_trace()`、JS/TS `debugger`、`console.debug(` 或带 `DEBUG` 字样的 `print`/`console.log`）、兼容声明或标记（标识符含 `compat` / `shim` 段，或注释开头的 `compat:`、`backwards-compat:`、`compat layer:`、`compat shim:`、`legacy shim:`）、feature flag（含 `FEATURE` 的大写标识符或 `featureFlag` / `feature_flag` 标识符）以及一次性脚本（文件名以 `tmp_`、`temp_`、`scratch_`、`oneoff_`、`one-off_`、`adhoc_`、`ad-hoc_` 开头）。测试文件不报告兼容层与 feature flag 启发式，避免把 fixture 当作生产临时代码。
- 相同类型且格式有效的标注可豁免同行或上一行的对应构造；一次性脚本由头部标注豁免整个文件。优先直接删除临时代码；兼容别名和 feature flag 默认不是永久设计。
