# 视频内容渠道 — B站 / 抖音 / 快手

## B站视频

字幕与详情见 [social.md](social.md) 的 B站章节。要点：
- bili-cli 免登录拿搜索/热门/详情；字幕走 OpenCLI
- **B站不要用 yt-dlp**（风控 412 拦截）

## 抖音（douyin）

实测（2026-09，国内直连）：首页可达；分享短链可读；**搜索需登录态 + 签名，脚本不可行**。

```bash
# 体检
tly-reach doctor --json   # 看 douyin 的 active_backend

# 视频元信息（yt-dlp 内置 Douyin extractor；无 Cookie 时部分受限）
yt-dlp --skip-download --print "%(title)s | %(uploader)s | %(duration)s | %(view_count)s" "SHARE_URL"

# 分享短链解析（v.douyin.com/xxx → 302 → 视频页，读页面 meta 拿标题/描述）
curl -s -L -o /dev/null -w "%{url_effective}\n" "https://v.douyin.com/SHARE_CODE/"
# 再用 Jina Reader 读最终页面（国内网络不通时改用浏览器）：
curl -s "https://r.jina.ai/FINAL_URL"
```

需要搜索时：引导用户在抖音 App/网页搜索后分享链接，Agent 逐条读取。

## 快手（kuaishou）

实测（2026-09，国内直连）：首页可达；分享短链可读；**搜索需登录 Cookie**。

```bash
# 体检
tly-reach doctor --json   # 看 kuaishou 的 active_backend

# 视频元信息（yt-dlp 内置 Kuaishou extractor；无 Cookie 时部分受限）
yt-dlp --skip-download --print "%(title)s | %(uploader)s | %(duration)s | %(view_count)s" "SHARE_URL"

# 分享短链解析（v.kuaishou.com / chenzhongtech.com → 302 → 视频页）
curl -s -L -o /dev/null -w "%{url_effective}\n" "https://v.kuaishou.com/SHARE_CODE/"
curl -s "https://r.jina.ai/FINAL_URL"
```

需要搜索时：同抖音，引导用户分享链接后逐条读取。

## 通用视频转文字（transcribe 命令）

`tly-reach transcribe URL` 可下载音频并用 Groq Whisper 转文字
（需 `tly-reach configure groq-key`，免费额度）。适合抖音/快手/B站的
语音内容摘录——yt-dlp 能下载到音频的视频都可用。

```bash
tly-reach transcribe "https://v.douyin.com/SHARE_CODE/"
```

## 注意事项

1. **不要批量硬撞**：抖音/快手风控敏感，同一分享链接读取失败不要超过 2 次重试。
2. **yt-dlp 时效**：extractor 随平台改版失效是常态，失败时降级到
   短链解析 + Jina Reader / 浏览器路径。
3. **输出验收**：以实际拿到标题/正文为准。
