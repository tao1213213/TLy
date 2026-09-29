# TLy Reach — 更新指南

## For Humans

把这句话复制给你的 AI Agent：

```
帮我更新 TLy Reach：https://raw.githubusercontent.com/tao1213213/TLy/v1.0.0/docs/update.md
```

---

## For AI Agents

### ⚠️ 工作区规则

**绝不在 agent 工作区创建文件、克隆仓库或运行命令。**
临时工作用系统临时目录，持久数据用 `~/.tly-reach/`。

### 目标

把 TLy Reach 更新到最新版本，刷新上游工具，验证一切正常。
除只有人能做的事（如浏览器扩展安装点击）外，用户不需要手动操作。

### Step 1: 检查当前版本

```bash
tly-reach check-update
```

提示"已是最新版本"则直接跳到 Step 4（验证）。否则继续。

### Step 2: 更新 TLy Reach 包

安装源**锁定**在本仓库（tao1213213/TLy）：

```bash
pip install --upgrade https://github.com/tao1213213/TLy/archive/refs/tags/v1.0.0.zip
```

> 提示 `externally-managed-environment`（PEP 668）说明原来用 pipx/venv 装的，
> 用对应命令：`pipx install --force <同上URL>`，或先激活 `~/.tly-reach-venv`。
> 发新版后把 URL 中 tag 替换为新版本号（`tly-reach check-update` 会给出）。

### Step 3: 刷新上游工具

只升级**已安装**的工具——不要装用户没要过的新工具：

```bash
# Python 系（已装才升）
which yt-dlp >/dev/null 2>&1 && { pipx install --force 'yt-dlp[default]' 2>/dev/null || uv tool install --force 'yt-dlp[default]' 2>/dev/null || python -m pip install -U 'yt-dlp[default]' 2>/dev/null; }
which bili   >/dev/null 2>&1 && { pipx upgrade bilibili-cli 2>/dev/null || uv tool upgrade bilibili-cli 2>/dev/null; }

# npm 系（已装才升）
which opencli >/dev/null 2>&1 && npm update -g @jackwener/opencli 2>/dev/null
```

### Step 4: 共存（不要卸载旧工具）

**绝不卸载用户已有的工具。** 退役后端仍在工作的场合继续作为兜底。
TLy Reach 自动绕开失效后端——删除与否由用户决定，不由你。

### Step 5: 验证

```bash
tly-reach version
tly-reach doctor
```

运行 `tly-reach doctor`（文本模式）会确保已检测的 agent skill 目录里存在
TLy Reach skill。用户已有 skill 时 doctor 保留本地自定义，不覆盖；
需要强制刷新内置 skill 时用 `tly-reach skill --install`。

检查 doctor 输出：

- 每个渠道 ✅ / [!]，多后端渠道（小红书/B站）报告 `当前后端：…`
- 之前可用的渠道变成 [X]/error 时按信息里的处方修复后复查

### Step 6: 汇报

1. 当前版本（`tly-reach version`）
2. 可用渠道数与各平台当前后端（doctor）
3. 需要用户做的事
4. 本次更新改了什么（`check-update` 展示的 release notes）

完成。
