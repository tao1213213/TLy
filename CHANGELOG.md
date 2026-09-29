# Changelog

## 1.0.0 — 2026-09-29

TLy Reach 首个版本。

基于 [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach) v1.5.0（MIT）
做中国本地化改造：

### 渠道

- **新增** 知乎：热榜免登录 API（实测国内直连可用）；搜索/完整回答需 z_c Cookie
- **新增** 抖音：网页可达性 + yt-dlp 视频元信息 + 分享短链解析
- **新增** 快手：网页可达性 + yt-dlp 视频元信息 + 分享短链解析
- **保留** B站（bili-cli / OpenCLI / 搜索 API）、小红书（OpenCLI / MCP / Cookie）、
  通用网页（Jina Reader）、RSS
- **移除** 境外与未保留渠道：Twitter/X、Reddit、Facebook、Instagram、YouTube、
  GitHub、LinkedIn、V2EX、雪球、小宇宙、Boss直聘、Exa 搜索

### 重命名与本地化

- `agent-reach` → `tly-reach`（命令名、包名 `tly_reach`、配置目录 `~/.tly-reach`）
- 安装/更新源**锁定**到 `tao1213213/TLy` 仓库固定 tag（不跟随可变分支）
- 凭据提取平台改为：小红书（Cookie-Editor 手工）/ B站（SESSDATA）/ 知乎（z_c）
- `configure` 新增 `zhihu-cookies`；移除 twitter/youtube/xueqiu 相关配置项
- README 瘦身重写；SKILL 与 references 重写为中国渠道版；移除多语言 README

### 上游致谢

所有上游渠道实现、安全加固（符号链接防护、原子私密写入、凭据脱敏）、
测试体系均继承自 Agent-Reach 及其贡献者。详见 LICENSE 与 README 致谢段。
