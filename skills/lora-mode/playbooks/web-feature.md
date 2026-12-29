# web-feature: 前端 / 全栈 Web 功能与页面

> **适用**：新建或改造 Web 应用、页面、组件、交互。**主导 skill**：`skill:oil-frontend`（实现）、`skill:oil-ui`（设计判断）。代码库治理标准见 `references/codebase-governance.md`。

## 步骤

1. **识别现状。** 读仓库约定、package.json/锁文件、脚本、现有组件、部署配置；判定新建 vs 改造。改造项目保留既有架构与工具，不为新而迁移。先确定用户要完成的真实任务，再比较设计便利。
2. **核实技术事实。** 新建项目、升级依赖或用不熟悉 API 前，查官方文档与当前稳定版本；不凭记忆写版本、命令或 API。
3. **确定用户流程。** 说明用户能看到的变化、实现方案、模块、风险、待决事项和验收方法。核对状态变化、组件与数据接口，避免循环依赖。选型读 `references/web/stack-selection.md`。
4. **设计系统必需，额外方向探索按需。** 所有含可见 UI 的 Web 改动都必须加载仓库内的 `skill:oil-ui`，由它处理方向、设计系统与一致性；小型可见 UI 改动仍加载 `skill:oil-ui`，但可跳过额外方向探索与对比原型。纯逻辑改动可跳过本步骤。运行时已安装 `skill:frontend-design` 时，可用它补充页面方向，但它不是必需依赖。重要的风格或状态选择优先用对比原型、截图等可视方式呈现；仅对用户尚未决定的事项停在确认点。标准见 `references/web/design-motion.md`。
5. **实现与交互精修。** 用 `skill:oil-frontend` 实现，沿用项目结构、组件和动效库。组件初稿完成后若有可见交互、状态反馈或动画，必须通过原生技能机制加载 `skill:emil-design-eng`，按其流程检查并精修，再验收；原生调用不可用时，以本文件所在目录为基准读取 `../../emil-design-eng/SKILL.md` 并执行检查。提前读取或自行打磨不替代后置步骤。保留已确认的页面方向，不为微交互新增依赖。
6. **验证交互。** 按 `references/web/quality-gates.md` 选择相关检查。用 `skill:functional-verification` 在真实页面核对受影响的状态和操作。动效需检查中断、快速重复输入和减少动态效果的设置。
7. **按风险审查。** 核对用户操作、错误提示和实际状态是否一致，检查重复组件和无效测试。需要独立审查时按 `references/review-protocol.md` 执行。进入 PR 时复用 `playbooks/pr-open.md` 的审查。
8. **按证据交付。** UI 变更附前后截图，覆盖窄屏（≤400px）与宽屏（≥1280px）。改动的控件验证鼠标和键盘路径。动效、时序或自动交互变化附短录屏。报告实际结果和未完成项。按项目要求上传证据，受阻时说明原因。

## 移交

验证媒体需要公开链接 → `skill:file-upload`；链接要写进 PR → `playbooks/file-pr.md`；需要公开链接或上线 → `playbooks/publish.md`；存量站整体改造 → `playbooks/static-site-release.md`。
