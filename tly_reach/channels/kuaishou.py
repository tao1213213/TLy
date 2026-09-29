# -*- coding: utf-8 -*-
"""快手 — 网页可达性 + yt-dlp 视频信息提取。

实测（2026-09，国内直连）：
  - GET https://www.kuaishou.com/ → 200（首页可达）
  - 分享短链 v.kuaishou.com / chenzhongtech.com 跳转到视频页
  - 站内搜索 GraphQL 接口需登录 Cookie，脚本直连不可行
  - yt-dlp 内置 Kuaishou extractor，可提取部分视频元信息（无 Cookie 时受限）
"""

import urllib.error
import urllib.request

from tly_reach.probe import probe_command

from .base import Channel

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
_TIMEOUT = 10
_HOME_URL = "https://www.kuaishou.com/"


def _home_ok() -> bool:
    """首页可达性探测：HTTP 状态码 < 500 即视为网络通。"""
    req = urllib.request.Request(_HOME_URL, headers={"User-Agent": _UA})
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            return resp.status < 500
    except urllib.error.HTTPError as e:
        # 4xx 也说明域名可达（反爬拦截 ≠ 网络不通）
        return e.code < 500
    except Exception:
        return False


class KuaishouChannel(Channel):
    name = "kuaishou"
    description = "快手视频与分享链接"
    backends = ["yt-dlp", "网页直连"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        from tly_reach.utils.url import host_matches

        return host_matches(url, "kuaishou.com", "v.kuaishou.com", "chenzhongtech.com")

    def check(self, config=None):
        self.active_backend = None

        # 后端 1：yt-dlp（视频元信息）
        probe = probe_command("yt-dlp", ["--version"], timeout=10, package="yt-dlp")
        yt_dlp_note = None
        if probe.status == "missing":
            yt_dlp_note = "yt-dlp 未安装：pipx install 'yt-dlp[default]'（可提取视频元信息）"
        elif probe.ok:
            self.active_backend = "yt-dlp"

        # 后端 2：网页直连（分享链接读取兜底）
        web_ok = _home_ok()
        if web_ok and self.active_backend is None:
            self.active_backend = "网页直连"

        if self.active_backend:
            msg = "快手可达，可读分享链接（v.kuaishou.com 短链重定向后读页面 meta）"
            if self.active_backend == "yt-dlp":
                msg += "；yt-dlp 可提取视频元信息"
            if yt_dlp_note:
                msg += "\n提示：" + yt_dlp_note
            return "ok", msg + "。搜索需登录 Cookie，请用浏览器搜索后投喂链接"

        if not web_ok:
            return "off", "快手网页不可达（检查网络）。搜索需登录 Cookie，浏览器搜索后投喂链接"

        return "warn", yt_dlp_note or "无可用的快手后端"
