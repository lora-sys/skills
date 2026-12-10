# 验证技能与 evidence 契约

## 生成还是维护

没有项目验收技能且用户要求生成时，用 `skill:functional-verification` 的生成流程。已有 `verify-<app>` 技能时直接维护，不重复创建。生成或维护前读项目真实入口、配置、测试和功能清单；未知项只问影响运行的必要事实。

## 文件位置

- Launch、Doctor、Drive、Evidence、Cleanup 放项目现有技能目录，按宿主使用 `.claude/skills/`、`.agents/skills/` 或等价位置。
- 功能地图指向实际脚本与入口。重复命令进入已有测试工具，不创建第二套 runner。
- 证据存任务目录或项目现有输出目录，标记为临时产物，不提交凭据、截图或私有 payload。

## 执行契约

1. 正常路径：通过真实入口操作，核对用户可见结果和外部副作用。
2. 失败路径：至少一个相关错误或边界，确认退出码、消息和状态没有虚假成功。
3. 环境核对：记录版本、端口、进程、配置和数据环境，排除旧实例或错误工作区。
4. 结果状态：`clean` 表示与现有断言一致；`changed` 表示行为变化需要核对；`blocked` 表示环境、权限或依赖阻止执行。
5. 证据包含命令、输入、输出和状态。静态检查单列，不标为真实入口验收。

## 维护规则

行为变化必须有需求或源码依据。不能为了通过而弱化断言。上游通用验证模板只作参考，项目脚本、启动方式和权限才是权威。

来源：改写自 pstack `skill:create-verification-skill`、`skill:maintain-verification-skill` 与 poteto-mode feature 流程，commit `c1a4e9f5775f9230341c4863b8cbf2be90d668d8`，MIT。
