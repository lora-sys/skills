# NeoDeck Local（完全离线 · 无 iframe）

本地编辑器使用 Kimi neo-ppt 前端镜像，单页运行：

- 无 iframe、无 www.kimi.com、无云同步 / 分享 / 云盘 / AI
- 本地打开 PPTD 文件夹并自动保存
- 官方编辑器内「导出」走本地 patched WASM

## 启动

```bash
cd editor
npx serve .
# 或 python3 -m http.server 55173
```

在浏览器中打开终端显示的本地网址。直接打开 `index.html` 会导致资源加载失败。

## 使用

1. **打开 PPTD 文件夹**（Chromium 可读写；其它浏览器可退化为只读上传）
2. 在官方编辑器 UI 中编辑
3. 顶栏 **导出** → 下载 PPTX / 图片（无分享、无 Google 云盘）

## 结构

```text
editor/
  index.html          # 唯一入口（官方 UI + 本地顶栏）
  local-bridge.js     # 取代 Penpal 父页面的本地桥
  local-shell.css
  neo-ppt/            # 官方前端镜像
    assets/
      pptd_wasm_bg-DPPWdROu.wasm   # 唯一一份 patched PPTX WASM（真源）
      index_bg-*.wasm              # resvg（渲染用，勿与上者混淆）
```

浏览器和 [Node.js 导出脚本](../scripts/local-export/README.md) 共用 `neo-ppt/assets/` 中的 PPTX 导出文件。安装技能时保留整个 `editor/` 目录。
