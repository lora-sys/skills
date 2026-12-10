# visual-refinement: 截图还原、视觉精修、像素级对齐

> **适用**：照设计稿还原、像素级对齐、视觉精修。**主导 skill**：`skill:oil-ui`（设计判断）、`skill:oil-frontend`（实现）。要求与既有基准一致时，必须遵循 `playbooks/visual-parity.md`，不得修改基准或比较门槛来制造通过。

## 步骤

1. **建立基准。** 双基准：目标（设计稿/参考图/用户描述）与现状（实际截图）。没有真实基准就先向用户要，不凭想象还原。
2. **差异清单。** 逐项列出布局、间距、字号字重、颜色、层级、圆角阴影、状态差异；每项可核对。
3. **出计划。** 按差异项排实现顺序；标注哪些是设计判断（`skill:oil-ui`）、哪些是实现问题（`skill:oil-frontend`）。
4. **实现。** `skill:oil-frontend` 逐项修改；设计判断类差异（层级、配色方向）先过 `skill:oil-ui` 确认再改。视觉标准读 `references/web/design-motion.md`，常见坑读 `references/web/common-pitfalls.md`。
5. **逐项复截对比。** 固定viewport、浏览器、缩放与渲染条件，与基准并排比对并运行图像 diff；逐项勾掉，不凭感觉宣布对齐。
6. **按风险审查。** 按差异清单核对截图、相关状态和回归面；命中路由的独立审查条件时按 `references/review-protocol.md` 做隔离审查。若随后进入 PR，由 `playbooks/pr-open.md` 的一次独立审查替代本步骤。
7. **按证据交付。** 前后并排对比图 + 差异清单核销表。

## 证据形态

同视口前后截图并排、差异清单逐项核销、残余差异说明（为何保留）。

## 移交

新方向级改动 → `playbooks/ui-design.md`；完成后要发布 → `playbooks/publish.md`。
