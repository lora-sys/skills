---
doc_type: markdown
id: DOC-SKILLS-OIL-MOTION-EFFECT-REFERENCES-LORA-INTEGRATION-MD
owner: lora-sys
status: active
---

# Lora 集成契约

上游 oil-motion-effect 的动效原则、工程配方和排查脚本保持原样。本页只规定 Lora 技能集中的调用和验收边界。

- 流程由 `skill:oil-ux` 决定，视觉结构由 `skill:oil-ui` 决定，本技能只负责动效手感与工程检查。
- 前端实现由 `skill:oil-frontend` 完成；真实浏览器、窄屏、宽屏和减弱动态效果验收按 `skill:functional-verification` 执行。
- 动效变更必须记录实际操作和录屏证据，不能只跑静态脚本。
- 上游镜像 `skills/oil-ui/` 禁止手改；本技能由该镜像的 `skills/oil-motion-effect` 同步而来。
- 来源：https://github.com/oil-oil/oil-ui ，commit `456e6cf29db8a19c5d709aaedd8f11e5b03448c0`，版本 `0.37.0`，MIT。
