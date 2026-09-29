# TLy Reach — 安装指南

## For Humans

把这句话复制给你的 AI Agent：

```
帮我安装 TLy Reach：https://raw.githubusercontent.com/tao1213213/TLy/v1.0.0/docs/install.md
```

> 🛡️ **默认安全**：`tly-reach install` 只检查环境、列出缺失依赖：
> ```
> 帮我安全检查并安装 TLy Reach：https://raw.githubusercontent.com/tao1213213/TLy/v1.0.0/docs/install.md
> ```
> 只有在你明确批准后才使用 `--system` 做系统级安装与配置写入。

---

## For AI Agents

### 目标

安装 TLy Reach 与上游工具，让用户的 Agent 获得中国互联网平台访问能力。
装好后直接使用上游工具（bili-cli、yt-dlp、OpenCLI、curl…）——
TLy Reach 是选择器、安装器、体检器和路由器，不是包装层。

### ⚠️ 边界

修复问题时遵守以下限制：

- 未经用户明确批准，**不要**运行需要提权的命令（sudo/管理员）
- **不要**修改 `~/.tly-reach/` 之外的系统文件
- **不要**安装本指南未列出的包
- **不要**禁用防火墙、安全设置或系统防护
- **不要**在 agent 工作区里克隆仓库、创建文件或运行命令
- 需要提权时，**告诉用户**需要什么，由用户决定

### 📁 目录规则

所有 TLy Reach 文件放专用目录——**绝不放 agent 工作区**：

| 用途 | 目录 | 示例 |
|---------|-----------|---------|
| 配置与凭据 | `~/.tly-reach/` | `~/.tly-reach/config.yaml` |
| 上游工具仓库 | `~/.tly-reach/tools/` | `~/.tly-reach/tools/xxx/` |
| 临时文件 | 系统临时目录 | `/tmp/`（Windows: `%TEMP%`） |
| Skills | `~/.openclaw/skills/tly-reach/` 等 | SKILL.md |

**为什么？** 在工作区克隆仓库或创建文件会污染用户项目目录。保持工作区干净。

### Step 1: 安装主体（固定版本源）

安装源**锁定**在用户自己的仓库 tag，不跟随可变分支：

```bash
# 推荐：pipx（最省心）
pipx install https://github.com/tao1213213/TLy/archive/refs/tags/v1.0.0.zip

tly-reach install --env=auto          # 只读体检（默认）
# 用户明确批准系统变更后：
tly-reach install --env=auto --system
```

```powershell
# Windows（Microsoft Store Python alias 时改用 py -3）
py -3 -m venv $env:USERPROFILE\.tly-reach-venv
$env:USERPROFILE\.tly-reach-venv\Scripts\Activate.ps1
python -m pip install https://github.com/tao1213213/TLy/archive/refs/tags/v1.0.0.zip
tly-reach install --env=auto
```

默认命令检查核心依赖（yt-dlp 配置、Node.js、bili-cli、OpenCLI）而不改动主机。
加 `--system`（需明确批准）后安装缺失组件并激活零配置渠道：

- 知乎热榜、B站搜索、抖音/快手分享链接、网页阅读（Jina Reader）、RSS

安装模式：

```bash
tly-reach install --env=auto            # 仅检查；安全默认
tly-reach install --env=auto --safe     # 同上（兼容保留）
tly-reach install --env=auto --system   # 明确允许外部/系统安装
tly-reach install --env=auto --dry-run  # 预览 --system 会做什么
```

### Step 2: 询问用户需要哪些可选渠道

基础装好后，**询问用户**还需要哪些：

> 基础渠道装好了！你现在可以让我读知乎热榜、搜B站、读抖音/快手分享链接、
> 看任意网页和 RSS。
>
> 还有这些可选渠道，你需要哪些？
>
> - 📕 **小红书** — 搜索、阅读（OpenCLI 只使用用户已经存在且明确控制的
>   Chrome 会话，不会把 Cookie 注入 OpenCLI；没有现成会话时用 Cookie-Editor
>   手工导出）
> - 📺 **B站字幕/高清** — 字幕需 OpenCLI；高清需 SESSDATA
>    （`tly-reach configure --from-browser chrome --platform bilibili`）
> - 💡 **知乎登录态** — 解锁搜索与完整回答
>    （`tly-reach configure --from-browser chrome --platform zhihu`）
> - 🎙️ **音视频转文字** — Groq Whisper 免费额度
>    （`tly-reach configure groq-key`）

用户选定后：

```bash
tly-reach install --env=auto --system --channels=xiaohongshu   # 装小红书后端
tly-reach install --env=auto --system --channels=opencli       # 装 OpenCLI
```

### Step 3: 体检验收

```bash
tly-reach version
tly-reach doctor
```

检查 doctor 输出：

- 每个渠道显示 ✅ / [!] 并附明确信息；多后端渠道（小红书/B站）报告 `当前后端：…`
- 之前可用的渠道变成 [X]/error 时，信息里含确切修复处方——照做后复查
- `--json` 输出同样数据（每渠道 `active_backend`）

### Step 4: 向用户汇报

1. 当前版本（`tly-reach version`）
2. 可用渠道数、各多后端平台当前使用的后端（来自 doctor）
3. 需要用户做的事（如 Chrome 扩展点击、Cookie-Editor 手工导出）

完成。
