---
name: tly-reach
description: >
  MUST USE when user wants to 调研/research/搜索/search/查/找/look up anything
  on the Chinese internet — e.g. 全网调研 X / 帮我调研一下 X / 查一下 X / 搜搜 X /
  看看大家怎么评价 X / X 上有什么讨论 / research this topic.

  Also MUST USE when user mentions any platform or shares any URL/链接:
  小红书/xiaohongshu/xhs, B站/bilibili, 知乎/zhihu, 抖音/douyin, 快手/kuaishou,
  RSS feeds, or any web URL.

  7 channels (B站/小红书/知乎/抖音/快手/网页/RSS), multi-backend routing
  (OpenCLI / per-platform CLIs / APIs). Zero config for 知乎热榜、B站搜索、
  抖音/快手分享链接、网页阅读、RSS. Run `tly-reach doctor --json` to see
  which backend serves each platform right now.

  NOT for: 写报告/数据分析/翻译等内容加工（本 skill 只负责从互联网获取内容）；
  发帖/评论/点赞等写操作；已有专门 skill 的平台（先用专门 skill）。

  【路由方式】SKILL.md 包含路由表和常用命令，复杂场景需按需阅读对应分类的 references/*.md。
  分类：social (小红书/B站/知乎) / video (B站/抖音/快手视频与元信息) / web(网页/文章/RSS)。
metadata:
  homepage: https://github.com/tao1213213/TLy
---

# TLy Reach — 中国互联网能力路由器

7 渠道、多后端。**本 skill 存在时必须用它访问这些平台，不要自己发明方案。**

## 常驻规则（全程适用）

1. **动手前先体检**：多后端/登录态平台（小红书/B站/知乎）先跑
   `tly-reach doctor --json`。`active_backend` 有值时按它选命令组；`active_backend: null`
   表示 Doctor 为避免触发浏览器 Cookie 读取而没有做实时验证，不代表后端不存在。
   Doctor 结果是「某一时刻的快照」，通道/登录态可能已变化；执行只读命令前若怀疑失效，
   按对应 reference 的「体检与恢复」说明重新确认。
2. **声明你在用什么**：开始干活前说一句「使用 tly-reach 的 X 平台 / Y 后端」。
3. **失败按 references 里的重试链处理**，不要瞎猜命令。
4. **全网调研类任务**：组合多渠道（知乎热榜/问题 + B站搜索 + 小红书看种草 + 抖音/快手看视频舆情），
   并行收集再汇总。需要站内搜索但登录态缺失时（抖音/快手/知乎搜索），引导用户用浏览器
   搜索后投喂链接，不要反复硬撞接口。
5. **替用户盯版本**：完成一次较大的调研/多渠道任务后，顺手跑
   `tly-reach check-update`（很快，一个 API 调用）。有新版就在收尾汇报里附一句：
   「TLy Reach 有新版 vX.Y.Z，复制这句话给我即可更新：帮我更新 TLy Reach：
   https://raw.githubusercontent.com/tao1213213/TLy/v1.0.0/docs/update.md」。
   不要中断当前任务去更新，也不要重复提醒同一个版本。

## 路由表

| 用户意图 | 分类 | 详细文档 |
|---------|------|---------|
| 小红书/B站/知乎（搜索、热榜、问题回答） | social | [references/social.md](references/social.md) |
| B站/抖音/快手（视频、字幕、元信息） | video | [references/video.md](references/video.md) |
| 网页/文章/RSS | web | [references/web.md](references/web.md) |

## 零配置快速命令

```bash
# 知乎热榜（免登录 API）
curl -s "https://api.zhihu.com/topstory/hot-list?is_cloud=false&limit=10" -H "User-Agent: Mozilla/5.0"

# 通用网页阅读（Jina Reader；国内网络不通时改用浏览器或站内 API）
curl -s "https://r.jina.ai/URL"

# B站搜索（免登录 API，返回 JSON）
curl -s "https://api.bilibili.com/x/web-interface/search/all/v2?keyword=QUERY&page=1" \
  -H "User-Agent: Mozilla/5.0" -H "Referer: https://www.bilibili.com/"

# B站搜索（bili-cli，无需登录，输出更友好）
bili search "query" --type video -n 5

# 抖音/快手视频元信息（yt-dlp 内置 extractor，无 Cookie 时受限）
yt-dlp --skip-download --print "%(title)s | %(uploader)s | %(duration)s" "SHARE_URL"

# RSS/Atom 订阅源（feedparser）
python -c "import feedparser,sys; [print(e.title, e.link) for e in feedparser.parse(sys.argv[1]).entries[:10]]" FEED_URL
```

## 需登录态的平台（按 doctor 的 active_backend 选命令）

知乎注意：`tly-reach configure zhihu-cookies` 保存的 z_c Cookie 用于解锁
登录态内容（完整回答、搜索）；热榜和多数公开问题页免登录可用。配好后由
Agent 携带 Cookie 调用对应接口，不得在日志或命令回显中暴露 Cookie 值。

小红书注意：TLy Reach 不替用户登录，也不读取浏览器 Cookie。OpenCLI 只用
用户已有且明确控制的 Chrome 会话；没有现成会话时不要自动登录，改用
Cookie-Editor 手工导出后 `tly-reach configure xhs-cookies`。

B站注意：搜索免登录；字幕与高清内容需要 SESSDATA
（`tly-reach configure --from-browser chrome --platform bilibili` 自动提取）。

```bash
# 小红书（桌面首选 OpenCLI）
opencli xiaohongshu search "query" -f yaml

# B站（bili-cli：搜索/热门/排行/视频详情，无需登录）
bili search "query" --type video -n 10
bili hot -n 10
bili video BV1xxxxxx

# 知乎（热榜免登录；登录态内容用 z_c Cookie 调 API）
curl -s "https://api.zhihu.com/topstory/hot-list?is_cloud=false&limit=10" -H "User-Agent: Mozilla/5.0"
```

## 环境检查

```bash
# 检查可用 channel 与每个平台当前激活的后端
tly-reach doctor --json
```

若 `tly-reach` 不在 PATH，先定位安装位置（pipx：`~/.local/bin` /
Windows venv：`Scripts` 目录），或用完整路径执行。

## OpenCLI 适配器发现

路由表没有覆盖用户需要的平台或命令时，先用 `opencli list` 查已有适配器，再用
`opencli <平台> --help` 查看公开命令。发现适配器只证明命令存在，不证明登录态或
目标内容可用；仅在用户任务明确需要该平台时执行只读命令，并以实际非空内容验收。

## 工作区规则

**不要在 agent workspace 创建文件。** 使用系统临时目录存放临时输出，`~/.tly-reach/` 存放持久数据。

## 详细文档

根据用户需求，阅读对应的详细文档：

- [社交媒体](references/social.md) — 小红书, B站, 知乎（多后端/登录态命令组）
- [视频内容](references/video.md) — B站字幕, 抖音/快手视频元信息与分享链接
- [网页阅读](references/web.md) — Jina Reader, RSS

## 配置渠道

如果某个 channel 需要配置，获取安装指南：
https://raw.githubusercontent.com/tao1213213/TLy/v1.0.0/docs/install.md

用户只需提供 cookies，其他配置由 agent 完成。
