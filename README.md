# TLy Reach

**给你的 AI Agent 一键接入中国互联网。**

每个平台最可靠的访问路径——已选好、装好、体检好。后端会失效，你不会察觉。

> TLy Reach 是 [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach)（MIT）的中国本地化分支，
> 渠道集裁剪为国内平台并新增知乎/抖音/快手。

## 支持平台

| 平台 | 装好即用 | 需配置 |
|---|---|---|
| 🌐 任意网页 | ✅ Jina Reader / 直连 | — |
| 📡 RSS/Atom | ✅ | — |
| 💡 知乎 | ✅ 热榜（免登录 API） | 搜索/完整回答需 z_c Cookie |
| 📺 B站 | ✅ 搜索（API / bili-cli） | 字幕需 OpenCLI；高清需 SESSDATA |
| 📕 小红书 | — | OpenCLI（Chrome 会话）/ Cookie |
| 🎬 抖音 | ✅ 分享链接 + 视频元信息 | 搜索需登录态（引导用户投喂链接） |
| 🎬 快手 | ✅ 分享链接 + 视频元信息 | 搜索需登录 Cookie |

## 它是什么

TLy Reach 是 CLI + Agent Skill，让能执行 shell 命令的 AI Agent
（Claude Code、Cursor、OpenClaw 等）获得互联网读取能力。它自己是
**选择器 + 安装器 + 体检器 + 路由器**，不做包装：装好后 Agent 直接调用
上游工具（bili-cli、yt-dlp、OpenCLI、curl…）。

核心机制：

1. **选择** — 每个平台选当前最可靠的后端
2. **安装** — `tly-reach install` 一键装配依赖
3. **体检** — `tly-reach doctor` 逐渠道报告状态与修复处方
4. **路由** — 后端失效自动降级到下一个候选

## 安装

把这句话复制给你的 Agent：

```
帮我安装 TLy Reach：https://raw.githubusercontent.com/tao1213213/TLy/v1.0.0/docs/install.md
```

> 🛡️ **默认安全**：`tly-reach install` 只检查环境、列出缺失依赖；
> 加 `--system` 才会真正安装，且需你明确批准。

详见 [docs/install.md](docs/install.md)。

## 快速开始

```bash
tly-reach install --env=auto          # 只读体检（默认）
tly-reach doctor                      # 逐渠道状态报告
tly-reach doctor --json               # 机器可读（含每渠道 active_backend）
```

装好后 Agent 就能直接用（零配置渠道示例）：

```bash
# 知乎热榜
curl -s "https://api.zhihu.com/topstory/hot-list?is_cloud=false&limit=10" -H "User-Agent: Mozilla/5.0"

# B站搜索
curl -s "https://api.bilibili.com/x/web-interface/search/all/v2?keyword=查询词&page=1" \
  -H "User-Agent: Mozilla/5.0" -H "Referer: https://www.bilibili.com/"

# 抖音/快手视频元信息
yt-dlp --skip-download --print "%(title)s | %(uploader)s" "分享链接"
```

## 可选配置

| 配置 | 命令 | 用途 |
|---|---|---|
| B站登录态 | `tly-reach configure --from-browser chrome --platform bilibili` | 自动提取 SESSDATA |
| 知乎登录态 | `tly-reach configure --from-browser chrome --platform zhihu` | 自动提取 z_c |
| 小红书 | `tly-reach install --system --channels=xiaohongshu` | OpenCLI 后端 |
| 音视频转文字 | `tly-reach configure groq-key` | Groq Whisper（免费额度） |

⚠️ 需要登录态的平台建议使用小号：脚本调用有触发平台风控的理论风险。
所有凭据只存本地 `~/.tly-reach/config.yaml`（0600 权限），绝不上传。

## 设计哲学

- **零付费 API**：所有后端都是免费工具；不依赖付费 API key
- **路由不包装**：Agent 直接调上游命令，无中间层损耗
- **诚实体检**：`doctor` 报告每个渠道当前真正可用的后端；爬虫是猫鼠游戏，
  修的是维护方，不是你
- **凭据本地化**：Cookie/Key 只存本地，脱敏后才进日志

## 文档

- [安装指南](docs/install.md)
- [更新指南](docs/update.md)
- [故障排查](docs/troubleshooting.md)
- [Cookie 导出](docs/cookie-export.md)

## 开发

```bash
git clone https://github.com/tao1213213/TLy.git
cd TLy
python -m venv .venv && . .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
pip install -c constraints.txt -e .[dev]
pytest -q
```

## 许可

MIT — 见 [LICENSE](LICENSE)。基于
[Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach)
（Copyright (c) 2025 Agent Eyes）改造。
