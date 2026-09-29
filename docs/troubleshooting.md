# 故障排查

## 通用第一步：体检

```bash
tly-reach doctor          # 文本报告，含每渠道修复处方
tly-reach doctor --json   # 机器可读（含每渠道 active_backend）
```

任何渠道异常，先看 doctor 的信息行——里面通常就有修复处方。

## 知乎：热榜 API 返回非 200

**症状：** `tly-reach doctor` 显示知乎 ⚠️

**原因：** 网络不通、或知乎接口变动。

**处理：**
1. 浏览器打开 https://www.zhihu.com 确认网络
2. 手动验证：`curl -s "https://api.zhihu.com/topstory/hot-list?is_cloud=false&limit=1"`
3. 仍失败则是接口变动，去仓库提 issue

## 知乎：搜索不可用

知乎搜索接口需要 x-zse-96 签名 + 登录态，脚本直连不可行。**正确姿势**：
用户浏览器搜索后投喂链接，Agent 读问题页（免登录部分）或用 z_c Cookie
（`tly-reach configure --from-browser chrome --platform zhihu`）。

## B站：搜索 API 返回 412

**症状：** curl 调 B站搜索 API 返回 412

**原因：** 风控拦截（缺 Referer/UA 或 IP 被标记）。

**处理：**
1. 确认带了 `Referer: https://www.bilibili.com/` 和正常浏览器 UA
2. 换 bili-cli：`pipx install bilibili-cli`
3. **不要用 yt-dlp 访问B站**（2026-06 起被 412 拦截，上游已移除该后端）

## B站：字幕拿不到

字幕需要 OpenCLI（复用 Chrome 会话）：
`tly-reach install --system --channels=opencli`，装 Chrome 扩展后
`opencli bilibili subtitle BV1xxxxxx`。

## 小红书：OpenCLI 搜不到

1. `opencli doctor` 确认扩展连接
2. Chrome 里确认 xiaohongshu.com 已登录（TLy Reach 不会替你登录）
3. 无 Chrome 会话时改用 Cookie-Editor 手工导出 →
   `tly-reach configure xhs-cookies`

## 抖音/快手：yt-dlp 提取失败

**症状：** `yt-dlp` 报错或拿不到标题

**原因：** 平台改版，extractor 失效是常态；或该视频需要登录。

**处理：**
1. 升级 yt-dlp：`pipx install --force 'yt-dlp[default]'`
2. 降级路径：解析分享短链拿最终 URL，用 Jina Reader / 浏览器读页面 meta
3. 搜索类需求：引导用户在 App 内搜索后分享链接

## Windows：`py -3` 打开 Microsoft Store

`python3` 是 Store alias。用 `py -3` 或实际安装目录的 python.exe。
详见 docs/install.md 的 Windows 章节。

## Windows：Cookie 自动提取失败

Windows 上浏览器 Cookie 数据库被系统加密锁定。两种路径：
1. `tly-reach configure --from-browser chrome --platform zhihu` 会尝试
   rookiepy/browser_cookie3 解密（需浏览器关闭）
2. 失败则用 Cookie-Editor 手工导出（见 docs/cookie-export.md）

## 安装/更新问题

```bash
tly-reach install --env=auto --dry-run   # 预览 --system 会做什么
pipx install --force https://github.com/tao1213213/TLy/archive/refs/tags/v1.0.0.zip
```

PEP 668（externally-managed-environment）：用 pipx 或 venv，见 docs/install.md。
