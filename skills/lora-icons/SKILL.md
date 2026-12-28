---
name: lora-icons
description: loraSys 专用手绘细线图标包：71 个 SVG、sprite.svg、preview.html 与地图 marker 资产；用于为 loraSys 页面、海报和文档选图标。
disable-model-invocation: true
---

# Lora Icons

loraSys 专用图标资产包。图标是手绘细线风格，墨黑 `#2b2620` 配朱红 `#c73e2e`。为 loraSys 页面、组件、海报或文档选图标时用本技能，不要混入 emoji 或其他图标库。

## 三层结构

1. **图标库**：`assets/lora-icons/*.svg`，71 个 SVG 本体是唯一来源，不是散文件。
2. **生成器**：`scripts/generate.py`，颜色、线宽、画布、箭头和品牌标规范都固化在脚本里。`build` 一次重新生成全部派生文件。
3. **技能说明**：本文件写风格铁律与用法，`references/icon-index.md` 是按用途分组的图标索引。

## 资产位置

- `assets/lora-icons/`：71 个 SVG 图标、`sprite.svg`（69 个线框图标的 symbol 合集，不含两个 marker）、`preview.html`（全量预览）、`README.md`（原始说明）。
- `assets/lora-icons.zip`：由 `build` 生成的完整上传包（含全部图标、sprite、预览和 README）。仓库 `.gitignore` 排除 `*.zip`，所以它是本地产物：需要上传时在本机跑一次 `build` 取用。
- `scripts/generate.py`：构建、审计与新增图标的唯一入口。
- `references/icon-index.md`：按用途分组的 71 个图标索引。
- 来源基准是 `/Users/lora/Downloads/lora-icons (1).zip`；`lora-icons.zip` 是旧版，没有 `sprite.svg`，不要用。

## 视觉规范

- 风格：手绘细线。
- 颜色：墨黑 `#2b2620` 为主，朱红 `#c73e2e` 点缀；marker 底色为奶油色 `#f7efdd`。
- 线宽：普通图标 1.7；marker 为 2 和 2.5。
- 画布：普通图标 `viewBox="0 0 24 24"`；地图 pin 为 `48x60`，底部居中锚点。
- 尺寸：16、20、24 px，按界面层级选，不要放大到失真。
- 箭头：装饰性外链/跳转只用 `arrow-ne.svg`（↗）和 `arrow-right.svg`（→）；功能方向控件可用 `arrow-up.svg`、`arrow-down.svg`、`arrow-left.svg`，不用于装饰。
- 品牌标：`brand-*.svg` 为细线单色，只使用墨黑，不加彩色填充。
- 复用：顶栏、页脚、搜索共用同一套图标，搜索统一用 `search.svg`。
- 控制：缩放用 `plus.svg` / `minus.svg`；暂停用 `pause.svg`（与 `play.svg` 成对）。
- 地图 pin：西安用 `marker-xian.svg`，鹿儿岛用 `marker-kagoshima.svg`。

## 用法

单图标：

```html
<img src="assets/lora-icons/star.svg" width="20" alt="star">
```

网站建议用 `sprite.svg` 一个文件管理全部图标，页面里一行引用：

```html
<svg width="20" height="20"><use href="assets/lora-icons/sprite.svg#star"></use></svg>
```

- 预览全部图标：在浏览器打开 `assets/lora-icons/preview.html`。
- 改色：替换 `stroke="#2b2620"` 为 `currentColor` 后用 CSS 控制，或直接替换 `stroke` 值。
- 选图标先查 `references/icon-index.md`；没有合适的再新增图标。

## 命令

在技能目录下运行：

```bash
# 规范化图标并重新生成 sprite.svg、preview.html、README.md、lora-icons.zip
python3 scripts/generate.py build

# 审计：校验规范与生成物是否同步，不写文件
python3 scripts/generate.py audit

# 新增图标：按文件名入库，自动 build
python3 scripts/generate.py add /path/to/new-icon.svg
```

`add` 会按文件名（或 `--name`）入库，自动把根节点规范成 24×24、1.7 线宽、墨黑描边，并重新生成 sprite、预览和 zip。品牌标出现朱红会被拒绝；新增后把图标补进 `references/icon-index.md`，审计会提示遗漏。

## 维护

- 不要手改 `sprite.svg`、`preview.html`、`README.md` 和 `assets/lora-icons.zip`，它们由 `scripts/generate.py build` 生成。
- 新增或替换图标用 `scripts/generate.py add` 或修改 `assets/lora-icons/` 里的 SVG 后跑 `build`，再跑 `audit` 确认通过。
- 只维护 skills 仓库里的资产；loraSys 代码集成由个人网站devops负责，本技能不改站点代码。
