# 社交媒体渠道 — 小红书 / B站 / 知乎

多后端路由。命令组按 `tly-reach doctor --json` 的 `active_backend` 选择。

## 小红书（xiaohongshu）

后端优先级：OpenCLI（桌面）> xiaohongshu-mcp（存量）> xhs-cli（存量）。

**权限边界**：TLy Reach 不替用户登录，不读取浏览器 Cookie。OpenCLI 只使用
用户已经存在且明确控制的 Chrome 会话，不会把 Cookie 注入 OpenCLI；
没有现成会话时不自动登录，改用 Cookie-Editor 手工导出后
`tly-reach configure xhs-cookies`。

```bash
# 体检
tly-reach doctor --json   # 看 xiaohongshu 的 active_backend

# 桌面（OpenCLI，复用用户 Chrome 登录态）
opencli xiaohongshu search "query" -f yaml
opencli xiaohongshu note NOTE_ID -f yaml

# 存量（Cookie-Editor 导出的完整 Cookie 字符串）
tly-reach configure xhs-cookies   # 按提示粘贴
```

失败重试链：OpenCLI 适配器失败 → 确认 Chrome 会话（`opencli doctor`）→
切换 Cookie-Editor 手工导出。Cookie 只在本地 `~/.tly-reach/config.yaml`，
绝不出现在日志/回显。

## B站（bilibili）

后端优先级：bili-cli（搜索/热门/详情，免登录）> OpenCLI（字幕，需 Chrome 会话）> 搜索 API（curl 兜底）。

注意：**B站不要用 yt-dlp**（风控 412 拦截，2026-06 实测），字幕走 OpenCLI。

```bash
# 免登录（bili-cli）
bili search "query" --type video -n 10
bili hot -n 10                    # 热门
bili video BV1xxxxxx              # 视频详情
bili up UID                       # UP 主信息

# 免登录（搜索 API 兜底，curl）
curl -s "https://api.bilibili.com/x/web-interface/search/all/v2?keyword=QUERY&page=1" \
  -H "User-Agent: Mozilla/5.0" -H "Referer: https://www.bilibili.com/"

# 字幕（OpenCLI，需 Chrome 登录态）
opencli bilibili subtitle BV1xxxxxx -f yaml

# 登录态（SESSDATA 自动提取，解锁高清/完整收藏）
tly-reach configure --from-browser chrome --platform bilibili
```

失败重试链：bili-cli 异常 → `bili status` 自检 → curl 搜索 API 兜底 →
Doctor 重新体检。上游 bili-cli 2026-03 起停更，接口变动时以 API 兜底为准。

## 知乎（zhihu）

热榜免登录；问题/回答页部分免登录；**搜索与完整回答需登录 Cookie（z_c）**。

```bash
# 热榜（免登录）
curl -s "https://api.zhihu.com/topstory/hot-list?is_cloud=false&limit=10" \
  -H "User-Agent: Mozilla/5.0"

# 问题页/回答（免登录可读部分；登录态内容更完整）
curl -s "https://www.zhihu.com/api/v4/questions/QUESTION_ID/answers?limit=10" \
  -H "User-Agent: Mozilla/5.0"
# 也可用 Jina Reader 渲染页面（JS 渲染过的正文）：
curl -s "https://r.jina.ai/https://www.zhihu.com/question/QUESTION_ID"

# 登录态配置（自动从浏览器提取 z_c）
tly-reach configure --from-browser chrome --platform zhihu
# 或手工粘贴：
tly-reach configure zhihu-cookies "z_c=你的z_c值"
```

失败重试链：热榜 API 失败 → 网络检查（`tly-reach doctor`）→ Jina Reader
读页面兜底。搜索接口需 x-zse-96 签名，脚本直连不可行——引导用户浏览器搜索后
投喂链接，不要硬撞。

## 通用注意事项

1. **Cookie 安全**：所有 Cookie 只存本地 `~/.tly-reach/config.yaml`（0600），
   不上传、不进日志、不回显。需要登录的平台建议用小号（脚本调用有触发
   平台风控的理论风险）。
2. **反爬现实**：平台风控策略随时变化；某命令突然失败先跑 Doctor 体检，
   再按重试链切换后端，不要原地重试超过 2 次。
3. **输出验收**：以实际非空内容为准；空结果 ≠ 命令成功。
