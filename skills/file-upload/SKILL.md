---
name: file-upload
description: 把截图、录屏、视频或指定文件上传到已配置的 Cloudflare R2 并返回可访问的公开链接；用于「上传这个 / 传截图 / 传录屏 / 传附件 / upload this asset / evidence link」等请求。
disable-model-invocation: true
---

# file-upload

把本地媒体文件默认上传到已配置的 Cloudflare R2，并返回经 HEAD 验证的公开链接。默认使用 `temp` 保留 90 天。上传脚本优先读取 `UPLOAD_TOKEN` 环境变量；macOS 上缺省时自动读取 Keychain 中的 `lora-file-upload` 项。

**绝不调用 `request_secret`，也不要求用户粘贴 `UPLOAD_TOKEN` 或 `UPLOAD_RELEASE_TOKEN`。** 如果当前环境无法读取已配置凭据，报告配置不可用并停止，不弹出令牌卡片，也不改传到其他服务。

## 触发与边界

- 自动模式：lora-mode 的 `web-feature` / `pr-open` 等流程产生验证媒体（截图、录屏）时，默认上传至 R2，再将返回的链接和验证结果交给 `file-pr` / `pr-open`。
- 手动模式：用户说「上传这张图 / 传录屏 / 传这个文件 / upload this asset」时，直接上传用户指定的文件；默认 `temp` 保留 90 天。
- 截图、录屏由 `run` / `agent-browser` / `ego-browser` / `preview_recording` 产生；PR 正文由 `file-pr` / `pr-open` 写入。
- 不上传 `.env`、密钥、令牌、个人私钥或任何用户未授权公开的文件。上传前按「安全检查」过一遍。

## 上传方式

### 自动模式

满足条件时直接执行：本任务产生了验证媒体，且项目 `AGENTS.md` 要求上传证据。使用已配置的 R2 凭据上传，不询问令牌。步骤：

1. 收集本次任务产生的媒体文件（截图、录屏、指定附件）。路径来自验证命令或会话产物。
2. 逐个上传（见「上传一个文件」）。
3. 把返回的链接和对应验证结果交给 `file-pr`，由它写进 PR 正文。

- 只上传本次调用**显式列出**的文件路径。禁止扫描 `artifacts/`、`/tmp/evidence/` 或会话目录来「收集」媒体；目录里可能有无关的草稿、日志或密钥。
- 本次任务没有明确文件路径时，不上传；未完成验证或未产生媒体时也不上传。自动模式不扩大写入、部署或发布权限。是否开 PR 由当前 lora-mode 流程决定，不作为上传门槛。

### 手动模式

用户明确指定文件或路径时：

1. 确认文件存在且不属于「安全检查」中的禁传类型。
2. 按用户指定的 retention 上传；未指定用 `temp`。
3. 上传脚本自动读取已有的环境变量或 Keychain 凭据。缺少凭据时停止并报告原因，不向用户索取令牌。
4. 返回公开链接，并说明保留时长（temp=90 天 / release=长期）。

## 上传一个文件

```bash
node scripts/upload.mjs <file> [--retention temp|release] [--confirm-release]
```

- `--retention temp`（默认）：对象写入 `temp/` 前缀，90 天后 R2 生命周期规则自动删除。验证截图、录屏一律用此值。
- `--retention release`：对象写入 `release/`，不设过期。只用于用户明确说「正式发布 / 长期保留」且确认承担永久存储成本的资产。必须同时传 `--confirm-release`，并设置 `UPLOAD_RELEASE_TOKEN`；签名服务单独校验该令牌。
- 输出：一行 JSON，含 `ok`、`file`、`key`、`url`、`retention`、`size`、`verified`。把 `url` 原样交给 `file-pr`。

批量上传多个文件：

```bash
node scripts/upload-many.mjs [--retention temp|release] [--confirm-release] [--force] <file> [<file> ...]
```

每个文件输出一行 JSON，最后一行汇总 `uploaded`、`failed` 和 `skipped`。单项失败时向 stderr 写入原因并继续。签名端返回 429 时停止请求，剩余文件标为 `skipped`。有失败时汇总的 `ok` 为 `false`，进程以非零状态退出。

**批量预算**：默认最多 10 个文件、总计 1 GiB；超出时脚本直接拒绝，并提示分批或 `--force`。`--force` 只放开本地预算，单文件 500 MiB 和签名端限速不变。不要把整个 artifacts 目录通配进来；只上传显式列出的文件。失败后只重跑失败项，不重跑整批，避免重复对象和额外写入费用。

### R2 成本边界（必须遵守）

- R2 出站流量不收费，成本来自存储量、Class A 写入操作和 Worker 请求。
- `temp/` 对象 90 天后由生命周期规则删除；该规则已在线上核验为 `prefix: temp/`、`maxAge: 7776000`。不要手动把验证资产写成 `release/` 前缀。
- 签名端限速为每 IP 每分钟 10 次。遇到 `429` 时脚本明确报出等待秒数；**停止操作**，不要在等待期内重试或重跑整批。
- 当前配额以 Cloudflare Dashboard 为准；本技能不假定免费额度永不变。批量上传前按上面的预算自检。

脚本内部行为（无需手动干预）：

- 按 `shared/policy.mjs` 校验文件名、扩展名、大小（上限 500 MiB）和保留策略。
- 调用 Worker `/presign` 拿短时效（15 分钟）PUT URL；429 会报出 `retry-after` 并停止，不重试风暴；其他可重试错误带指数退避，最多 3 次。
- 直接 `PUT` 文件到 R2。每次签名后最多尝试 3 次，仅网络错误、429 和服务端错误会重试。首次 `PUT` 流程返回 403 时重新签名一次。
- 上传完成后用 `HEAD` 请求校验公开链接可访问；HEAD 只读取响应头，不会下载整个视频。校验失败时报告「上传成功但公开链接不可访问」，不返回坏链。
- 自动重命名：清理文件名、加 UTC 时间戳和随机后缀，避免同名覆盖；重复上传同一文件会生成新对象，因此不要重跑已成功的上传。

### 紧凑格式优先（节省存储和传输）

| 证据类型 | 首选 | 避免 | 原因 |
| --- | --- | --- | --- |
| 截图 | WebP / PNG | GIF | GIF 对屏幕内容体积非常大 |
| 录屏 | MP4 (H.264 + AAC) / WebM | MOV / M4V | MOV 常为 HEVC/ProRes，浏览器无法内联播放 |
| 附件 | 明确指定的小文件 | ZIP / 日志大文件 | 不在证据范围内时不要上传 |

不强制转换已有文件；只在需要转码或重新截图时，优先选择上表左侧格式。

### 视频可播放性

链接要能在 GitHub PR 中直接点开播放，视频文件必须满足：

- 容器为 MP4 或 WebM，编码为 **H.264 (AVC) + AAC**；带 `+faststart` 标志的 MP4 可在浏览器中边下边播。
- `.mov`（macOS 录屏默认格式）经常是 HEVC/ProRes，浏览器无法内联播放。上传前若本机有 `ffmpeg`，转码：

```bash
ffmpeg -i input.mov -c:v libx264 -pix_fmt yuv420p -crf 26 -preset veryfast -movflags +faststart -c:a aac output.mp4
```

- 没有 `ffmpeg` 时按原格式上传，并在回复中如实说明「链接可下载，但浏览器可能无法内联播放」。不为此阻塞其他工作。

## 环境变量契约

脚本自动读取：

| 变量 | 说明 |
| --- | --- |
| `UPLOAD_TOKEN` | 调用 `/presign` 的 Bearer 令牌；优先读环境变量，macOS 上缺省时读取 Keychain 的 `lora-file-upload` 项。不得向用户索取。 |

`UPLOAD_SIGNER_URL` 默认指向本仓库部署的签名服务；其他部署可通过环境变量覆盖。签名 Worker 同时接受兼容令牌 `UPLOAD_TOKEN` 和按使用者命名的 Worker Secrets（例如 `UPLOAD_TOKEN_LORA`）。给个人配置令牌时新增专属 Secret，不要覆盖仍供其他客户端使用的 `UPLOAD_TOKEN`。

macOS 上的 `lora-file-upload` Keychain 项通过非交互式系统 API 读取。上传脚本不会弹出钥匙串密码提示；如果读取权限不足，它会报错退出。需要代理时，在启动支持环境代理的 Node 之前设置 `NODE_USE_ENV_PROXY=1` 和 `HTTPS_PROXY`。

可选：

| 变量 | 说明 |
| --- | --- |
| `R2_PUBLIC_BASE_URL` | 签名服务未返回 `publicUrl` 时的兜底域名根 |
| `UPLOAD_RELEASE_TOKEN` | 仅发布资产需要；与 Worker Secret `UPLOAD_RELEASE_TOKEN` 同值 |

验证资产流程不应设置 `UPLOAD_RELEASE_TOKEN`；这样即使误传 `--retention release` 也会在请求签名前失败。任何情况下都不得向用户索取此令牌。

搭建桶、域名、CORS、生命周期规则和 Worker Secrets 的完整步骤见 `references/setup.md`。首次使用或上传失败时先读该文档。

## 安全检查

上传前逐项确认，命中任一项则停止并说明原因：

- 文件名或内容疑似 `.env`、`.env.*`、`id_rsa`、`.pem`、`.key`、凭证或 token 文件。
- 目录含 `node_modules/`、`.git/`、`__pycache__/` 或构建产物缓存。
- 用户未明确授权公开的私人数据、个人信息、内部链接或敏感业务内容。
- 无法判断能否公开时：不上传，先就公开范围向用户提出具体澄清。

## 与 file-pr 的交接

本技能只输出「链接 + 元数据」，不写 PR。优先用结构化 JSON 交接，把「链接 → 验证动作 → 命令结果」绑定成一条记录；取 `upload-many.mjs` 中成功的文件记录，不要把汇总行当作证据：

```json
{
  "version": "1.0",
  "evidence": [
    {
      "claim": "checkout flow works with a valid cart",
      "command": "npm run test:e2e -- cart.spec.ts",
      "status": "passed",
      "mediaType": "video",
      "url": "<upload 返回的 url>",
      "file": "artifacts/cart.mp4",
      "retention": "temp"
    }
  ]
}
```

`claim`、`command`、`status` 由调用方（lora-mode / file-pr）补齐；`file-upload` 负责 `url`、`file`、`retention`、`size`。没有验证上下文时，退回简表：

```
- 文件：screenshot-wide.png → 链接：<url>（temp，90 天）
- 文件：flow.webm        → 链接：<url>（temp，90 天）
```

- 截图链接交给 `file-pr` 时必须写成 `![alt](url)`，不要写成普通链接；否则 PR 不渲染图片。
- 视频链接交给 `file-pr` 时写成可点击链接。GitHub 评论中的远程视频链接不保证内联播放，因此不得声称“已内联播放”。
- `file-pr` 将它们放进 PR 正文的证据区。链接必须是本次上传真实返回的值，不得编造或复用过期链接。

## 失败处理

- 配置类错误（缺 env、401、桶不存在）：读 `references/setup.md` 修复；如果当前会话无法访问已配置的令牌，说明配置或环境问题并停止，绝不调用 `request_secret`。
- 文件类错误（类型不支持、超限）：按错误提示处理；用户坚持上传不支持类型时说明限制，不绕过校验。
- 网络类错误：脚本已自动重试；仍失败时报告错误码和文件，不重复手动盲试。
- 公开链接不可访问：R2 自定义域绑定或 CORS 未生效，按 `references/setup.md` 排查；不要返回坏链。
- 不得因为上传失败而阻塞其余独立工作；其他验证、PR 草稿照常完成，并把上传状态标为受阻。
