---
name: create-verification-skill
description: 用户明确要求为项目创建可复用的验收技能时使用。单次验收用 functional-verification。
disable-model-invocation: true
---

# 创建项目验收技能

1. 在项目现有技能目录中查找 `verify-<app>`。已覆盖目标时用 `skill:maintain-verification-skill`。涉及多个应用时，先确定用户要验证的入口。
2. 查项目的启动命令、已有测试和配置。从真实入口走一遍指定流程。记录准备条件、就绪信号、操作、可观察结果、相关失败路径和清理方法。优先复用现有命令，不引入另一套运行工具。
3. 在项目技能目录写一份 `verify-<app>/SKILL.md`。在文件头写 `name`、具体的 `description` 和项目要求的调用策略。正文只写上一步确认过的操作，链接已有命令。不按功能创建目录、索引或报告。
4. 只按新说明复跑。按 [真实入口验收](../functional-verification/SKILL.md) 核对版本、隔离数据、结果和副作用。无法运行的步骤说明缺少的条件，不能标为通过。验收结束后清理本次资源，保留用户需要的证据。

只在授权范围内创建技能。不要触碰生产数据、提交、推送或发布。
