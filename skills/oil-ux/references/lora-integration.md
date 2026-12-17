---
doc_type: markdown
id: DOC-SKILLS-OIL-UX-REFERENCES-LORA-INTEGRATION-MD
owner: lora-sys
status: active
---

# Lora 集成契约

上游 oil-ux 的流程、判断和交付规则保持原样。本页只规定它在 Lora 技能集中的路由、权限和验收边界。

## 职责边界

| 技能 | 负责 | 不负责 |
| --- | --- | --- |
| `skill:oil-ux` | 用户目标、必要决定、操作路径、错误恢复和流程交付 | 页面实现、视觉设计和动效手感 |
| `skill:oil-ui` | 视觉系统、界面结构和真实浏览器验收 | 替用户决定业务流程 |
| `skill:oil-frontend` | 组件、状态、数据流和前端工程实现 | 产品流程决策 |
| `skill:oil-motion-effect` | 转场、反馈、滚动和动效工程检查 | 静态排版和业务流程 |
| `skill:functional-verification` | 从真实入口验证 Web、桌面、CLI 和集成行为 | 用静态检查替代实际操作 |
| `skill:doc-studio` / `skill:doc-guard` | 仓库内流程文档、PRD、ADR、plan 和报告的结构与门禁 | 代替真实用户走查 |

## 路由

- 新功能或流程优化：先 `skill:oil-ux`，确认路径和恢复策略。
- 需要界面：把 oil-ux 的交付物交给 `skill:oil-ui`；工程实现由 `skill:oil-frontend` 完成。
- 需要动效：加载 `skill:oil-motion-effect`，并由 `skill:functional-verification` 做真实入口验收。
- 只审查现有流程：停留在 oil-ux 的走查和问题清单，不顺手改代码。
- 流程结果写入仓库文档：再走 `skill:doc-studio` 与 `skill:doc-guard`，保留 source packet 和观察证据。

## 权限与证据

- 只在获准的测试环境和数据里操作。真实扣费、对外发送、删除和生产配置修改必须先获得明确授权。
- 文档、截图和源码只能支持静态分析；只有实际操作过的部分才算走查。
- 独立走查需要隔离执行者。做不到时标明是自查，不写成独立验证。
- 上游镜像 `skills/oil-ui/` 禁止手改；升级由 `.github/workflows/sync-oil.yml` 完成。

## 来源

- 上游仓库：https://github.com/oil-oil/oil-ui
- 来源路径：`skills/oil-ux`
- 同步 commit：`456e6cf29db8a19c5d709aaedd8f11e5b03448c0`
- 版本：`0.37.0`
- 许可证：MIT，见 `skills/oil-ux/LICENSE`。
