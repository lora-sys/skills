---
name: generate-image
description: 使用七牛云 Modelink 生成、编辑或合成位图图像；代码级 SVG 与矢量图表除外。
disable-model-invocation: true
license: MIT
metadata:
  version: "1.4"
  author: lora
  api: Qiniu Modelink (https://api.qnaigc.com/v1)
  primaryEnv: MODELINK_API_KEY
---

# Generate Image（七牛云 Modelink）

通过七牛云 Modelink 网关生成和编辑图片，默认模型是 GPT-Image-2.5-Flare（Modelink 模型 ID `openai/gpt-image-2.5-flare`）。一个 key 可用 GPT Image 系列和 Gemini 图像系列。

在 Modelink 调用时以详情页的完整模型 ID 为准：`openai/gpt-image-2.5-flare`（别名 `gpt-image-2.5-flare`）。列表接口不一定显示完整 ID。

## 何时使用

**用它：** 照片级图片、插画、海报和封面视觉、概念图、项目配图、带透明底的素材、图片编辑与多图合成。

**不用它：** 流程图/架构图/电路图等代码级示意图（用 SVG/HTML/CSS 直接画）、矢量 logo 且必须是 SVG 格式（同样代码画）。仓库里的 `step_image`（StepFun）是另一个可选的图像后端，本 skill 是默认首选。

## API Key

调用脚本按以下顺序解析 key（**绝不硬编码、绝不写进仓库文件**）：

1. `--api-key`（仅一次性使用，避免出现在共享日志里）
2. `MODELINK_API_KEY` 环境变量
3. `~/.modelink/.env`（推荐：在仓库外，天然不会被 git 提交）
4. 工作目录向上搜索到的 `.env` 文件（必须保持 gitignored）

没有 key 时脚本会退出并给出配置说明。key 在 Modelink 控制台创建。

## 快速开始

```bash
# 文生图（默认 openai/gpt-image-2.5-flare，quality medium / 1024x1024 / n 1 / png）
python scripts/generate_image.py "山顶日落，photorealistic，暖色，无文字"

# 横版海报
python scripts/generate_image.py "..." --size 1536x1024

# 编辑已有图片（图生图，最多 16 张参考图）
python scripts/generate_image.py "把天空改成紫色" -i photo.jpg -o edited.png

# 透明底（PNG）
python scripts/generate_image.py "吉祥物贴纸" --background transparent -o mascot.png

# 更高质量档（更贵，慎用）
python scripts/generate_image.py "..." --quality high

# Gemini 备选（14 档画幅 / 1K–8K / 思考深度）
python scripts/generate_image.py "..." -m google/gemini-nano-banana-3 --resolution 1K --aspect-ratio 16:9
```

路径相对本 skill 目录。输出默认写到当前目录 `generated_image.<ext>`，扩展名跟随 API 返回格式。**生成后必须回读图片检查**：构图、画幅、文字是否正确，模型不会主动报错。

## 选模型

默认 `openai/gpt-image-2.5-flare`。

| 需求 | 模型 |
| --- | --- |
| 默认：日常生图、编辑、创作者素材、快速原型 | `openai/gpt-image-2.5-flare` |
| 同系列备选 | `openai/gpt-image-2.5-sunburst`、`openai/gpt-image-2` |
| Gemini 备选：14 档画幅、1K–8K、思考深度、透明通道/分层 SVG | `google/gemini-nano-banana-3`、`google/gemini-3.1-flash-image` |

路由由脚本自动处理：模型名含 `gemini` 走 chat 接口（`/v1/chat/completions`），其余走 OpenAI Images 原厂直通接口（`/bypass/openai/v1/images/generations|edits`）。

### GPT-Image-2.5-Flare

- 厂商 OpenAI；Modelink 模型 ID `openai/gpt-image-2.5-flare`，别名 `gpt-image-2.5-flare`。
- 面向速度的图像生成与编辑模型，适合高并发日常生图、创作者内容和快速原型；上下文 400K。
- 支持文生图与参考图编辑，最多 16 张参考图和可选遮罩；支持 `background`（auto/transparent/opaque）、`output_format`（png/jpeg/webp）、`output_compression`（0–100，jpeg/webp）。
- `quality` 可选 auto/low/medium/high/xhigh/max（GPT Image 2 只到 high）。
- **默认 quality 是 high，不是 medium。** 不写 `quality` 就按 high 跑，1K 约 $0.053/张；必须每次显式写 `"quality": "medium"`，1K 约 $0.0132/张。脚本默认总是显式发送 `quality: medium`。
- 推荐默认配置：

```json
{
  "model": "openai/gpt-image-2.5-flare",
  "quality": "medium",
  "size": "1024x1024",
  "n": 1,
  "output_format": "png"
}
```

- 计费：图片输出 $30/M tokens、图片输入 $8/M tokens、文本输入 $5/M tokens；medium 1K 约 $0.0132/张，1000 张约 $13.2；high 1K 约 $0.053/张，是 medium 的 4 倍。以控制台账单为准。

### Gemini-Nano-Banana-3（备选）

- 厂商 Google；Modelink 模型 ID `google/gemini-nano-banana-3`，别名 `gemini-nano-banana-3`；Google 官方 Model ID `gemini-nano-banana-3`。
- 多模态：输入和输出含文本、图片；上下文 128K，最大输出 64K。
- 能力：高分辨率图像生成、对话式编辑、原生透明通道、图层拆分、对象分割、可提示的密集视觉感知、Google 网页与图片搜索增强、minimal/medium/high 三档思考深度、可编辑分层 SVG 输出；适用于电商素材、信息图、多轮图像编辑和高分辨率创意生产。
- 输入参考图格式：PNG、JPEG、WebP、HEIC、HEIF；最多 14 张。
- 输出：PNG、JPEG、分层 SVG。8K 下的 4:1、1:4、8:1、1:8 画幅不支持 WebP。
- 参数（Gemini 原生名）：`imageSize`（1K/2K/4K/8K，也可自定义宽高，约 512×512–2048×2048）、`aspectRatio`（1:1、2:3、3:2、3:4、4:3、4:5、5:4、9:16、16:9、21:9、1:4、4:1、1:8、8:1 共 14 档）、`thinkingLevel`（MINIMAL/MEDIUM/HIGH）、`background`（AUTO/OPAQUE/TRANSPARENT）、`task`（TEXT_TO_IMAGE/EDIT/IMAGE_TO_IMAGE/VIDEO_TO_IMAGE）。这些参数名是 Gemini 原生写法；chat 路由对应 `image_config.image_size`、`image_config.aspect_ratio`、`reasoning_effort`、`image_config.background`，脚本按是否传 `-i` 自动选择生成或编辑。
- 不支持 `temperature`、`topP`、`topK`、`seed`，传了会报错。
- 计费：图片输出 $30/M tokens（¥207/M），按张估算 1K 约 $0.0336、2K 约 $0.0504、4K 约 $0.113、8K 约 $0.3402；输入 $1.50/M（¥10.35/M）、文本输出 $7.50/M、联网搜索 $0.014/次（¥0.0966/次）。Modelink 详情页未提 Batch 半价，按无半价估算。以控制台账单为准。

## 参数按模型路由分流

发一个模型不支持的参数会被拒绝，脚本会在**发请求前**本地拦截并提示：

- **GPT Image 系列（images 路由）**：`--quality`（auto/low/medium/high，2.5/2.6 另有 xhigh/max；默认 `medium`，总是显式发送）、`--size`（默认 `1024x1024`；可选 `auto`、`宽x高` 或预设 `1024x1024`/`1536x1024`/`1024x1536`/`2048x2048`/`2048x1152`/`3840x2160`/`2160x3840`；自定义要求 16 的倍数、最长边 ≤3840、长短边比 ≤3:1、总像素 655360–8294400）、`--n`（默认 1）、`--output-format`（png/jpeg/webp，默认 png）、`--background`（auto/transparent/opaque）、`--output-compression`（0–100，仅 jpeg/webp）。
- **Gemini 系列（chat 路由）**：`--aspect-ratio`（14 档，默认 `3:4`）、`--resolution`（1K/2K/4K/8K，默认 `2K`）、`--thinking-level`（minimal/medium/high，默认 `medium`）、`--background`（auto/transparent/opaque，默认 auto；透明背景仅 PNG）、`--output-format`（png/jpeg，不传时由 API 输出 PNG）。

默认配置：GPT Image 系列为 `quality=medium`、`size=1024x1024`、`n=1`、`output_format=png`；Gemini 系列为 `imageSize=2K`、`aspectRatio=3:4`、`background=AUTO`、`thinkingLevel=MEDIUM`。`--dry-run` 免费打印完整请求体，先验证再花钱。

## 写 prompt

prompt 质量比选模型更影响产出。每方面一句话：

1. **主体**——画面里有什么、占多大。"一支移液枪头悬于 96 孔板上方。"
2. **媒介与风格**——摄影、水彩、3D 渲染、扁平矢量、科学插画。
3. **光影与色板**——"柔和漫射光，冷蓝白配色。"
4. **构图**——"广角，主体偏左，右侧留白放标题。"（给海报/幻灯片留标题位是最有用的构图指令）
5. **排除项**——"无文字、无标签、无水印。"

迭代措辞时走下面的「默认工作流」。

## 默认工作流：GPT-Image-2.5-Flare，每次显式 quality medium

1. **默认配置**：`openai/gpt-image-2.5-flare` + `quality: medium` + `1024x1024` + `n: 1` + `output_format: png`，1K 约 $0.0132/张。脚本已把 `quality: medium` 作为默认并每次显式发送，避免落到 API 默认的 high（约 $0.053/张，是 medium 的 4 倍）。
2. **试方向/迭代**：保持 medium 和默认 `1024x1024`，改措辞和构图；需要横版/竖版用 `--size 1536x1024` 或 `1024x1536`。
3. **定稿**：满意后用更大的 size（如 `2048x2048`），或需要更多细节时再考虑 `--quality high`/`xhigh`/`max`，先看单价再决定。
4. **需要 14 档画幅、1K–8K、思考深度或透明通道/分层 SVG** 时切到 Gemini-Nano-Banana-3（`-m google/gemini-nano-banana-3`），按 1K 试方向、2K 定稿，4K/8K 按需。

价格为刊例价估算，以控制台账单为准。

## 编辑与参考图

`-i/--input` 可重复，最多 16 张（`google/gemini-nano-banana-3` 最多 14 张）；接受本地路径、HTTP(S) URL 或 data URL。本地文件自动 base64 编码。支持 png/jpeg/webp/gif/heic/heif。

GPT Image 2.5 的 JSON 编辑请求使用 `images` 数组（每项 `{"image_url": ...}`）；脚本已处理，直连时不要用 `image` 字段。

```bash
# 单图编辑
python scripts/generate_image.py "给这个人加上墨镜" -i portrait.png

# 多图合成
python scripts/generate_image.py "把这两种风格融合" -i style_a.png -i style_b.jpg -o blend.png
```

编辑时指令要具体："把天空换成日落色" 好过 "改一下天空"。

蒙版局部编辑、图层拆分、图片放大、分层 SVG 走 Modelink 的 FAL 队列接口（`/queue/google/nano-banana-3/...`），当前脚本只封装同步生成与编辑。

## 脚本参数

| 参数 | 作用 |
| --- | --- |
| `prompt` | 图片描述或编辑指令（必填） |
| `-m`, `--model` | 模型 ID（默认 `openai/gpt-image-2.5-flare`） |
| `-o`, `--output` | 输出路径（默认 `generated_image.<ext>`） |
| `-i`, `--input` | 参考图：路径/URL/data URL，可重复，最多 16 张（nano-banana-3 为 14 张） |
| `--n` | 单次请求数量（gpt-image，默认 1） |
| `--size` | `auto`/`宽x高`/预设（gpt-image，默认 `1024x1024`） |
| `--quality` | auto/low/medium/high（gpt-image 2）；2.5/2.6 另有 xhigh/max；默认 `medium`，总是显式发送 |
| `--background` | auto/transparent/opaque（gpt-image；gemini 走 `image_config.background`） |
| `--output-format` | png/jpeg/webp（gpt-image，默认 png）；gemini 仅 png/jpeg |
| `--output-compression` | 0–100，仅 jpeg/webp（gpt-image） |
| `--aspect-ratio` | 画幅比例，14 档（gemini，默认 3:4） |
| `--resolution` | 1K/2K/4K/8K（gemini，默认 2K） |
| `--thinking-level` | minimal/medium/high（gemini，默认 medium） |
| `--api-key` | 临时覆盖 key 解析 |
| `--base-url` | 覆盖 chat API 地址（默认 `https://api.qnaigc.com/v1`） |
| `--images-base-url` | 覆盖 GPT Image API 地址（默认 `https://api.qnaigc.com/bypass/openai/v1`） |
| `--timeout` | 单请求超时秒数（默认 300） |
| `--retries` | 429/5xx/网络错误重试次数（默认 2） |
| `--dry-run` | 打印请求体后退出，不发送不计费 |
| `--list-models [FILTER]` | 列出网关模型 ID（可子串过滤），免 key |

## API 形态（不经脚本直连时）

GPT Image 2.5 Flare 走同步 OpenAI Images 原厂直通接口。

文生图 `POST /bypass/openai/v1/images/generations`：

```bash
curl -s https://api.qnaigc.com/bypass/openai/v1/images/generations \
  -H "Authorization: Bearer $MODELINK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openai/gpt-image-2.5-flare",
    "prompt": "白墙前的红色自行车",
    "quality": "medium",
    "size": "1024x1024",
    "n": 1,
    "output_format": "png"
  }'
```

编辑 `POST /bypass/openai/v1/images/edits`：

```bash
curl -s https://api.qnaigc.com/bypass/openai/v1/images/edits \
  -H "Authorization: Bearer $MODELINK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openai/gpt-image-2.5-flare",
    "prompt": "把背景改成日落海滩",
    "images": [{"image_url": "https://example.com/source.png"}],
    "quality": "medium",
    "size": "1024x1024",
    "n": 1,
    "output_format": "png"
  }'
```

响应中 `data[].b64_json` 是裸 base64（非 data URL），`usage` 返回 token 计数；图片输出按 $30/M tokens 计费。

Gemini 系列走 `POST /v1/chat/completions`，图片在 `choices[0].message.images[].image_url.url`（data URL）。`image_config.background` 可传 `AUTO`/`TRANSPARENT`/`OPAQUE`（透明背景仅 PNG）。参考图作为 `image_url` 放在 `messages[].content` 中。

```bash
curl -s https://api.qnaigc.com/v1/chat/completions \
  -H "Authorization: Bearer $MODELINK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "google/gemini-nano-banana-3",
    "messages": [{"role": "user", "content": [{"type": "text", "text": "白墙前的红色自行车"}]}],
    "modalities": ["image", "text"],
    "reasoning_effort": "medium",
    "image_config": {"aspect_ratio": "3:4", "image_size": "2K", "background": "AUTO"}
  }'
```

## 注意事项

- **默认 quality 陷阱**：GPT-Image-2.5-Flare 省略 `quality` 时按 high 计费（1K 约 $0.053/张）；直连时每次都写 `"quality": "medium"`（1K 约 $0.0132/张）。脚本已默认显式发送 medium。
- **模型不可信于文字**：图内文字常拼错或乱码，需要文字时让模型"no text"，再用代码叠加真实文字。
- **生成图是插画不是证据**：永远不要把生成图当作显微、成像、实验结果的替代；配图需标注"AI 生成/示意"。
- **计费请求**：迭代措辞时用 medium 和默认 `1024x1024`；`--dry-run` 免费。生成耗时约 5–60 秒。
- **隐私**：参考图会上传到七牛云网关，不要发送未公开的敏感数据或受隐私约束的图片。
- **安全**：key 只放环境变量或 gitignored 文件；不要写进仓库、日志或截图。一旦泄露立即在控制台禁用并轮换。
- **拒绝**：内容政策拒绝通常表现为无图返回或 400/403，改写措辞重试；临床与解剖类题材更容易触发。
- 429/5xx 自动重试；4xx 不重试——那说明请求本身要改。
