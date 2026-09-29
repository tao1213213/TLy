# -*- coding: utf-8 -*-
"""知乎 — 热榜 API 免登录可用；搜索/个性化内容需登录 Cookie（z_c）。

实测（2026-09，国内直连）：
  - GET https://api.zhihu.com/topstory/hot-list?is_cloud=false&limit=N → 200 JSON
  - 问题页/回答页部分 API 免登录可读（api.zhihu.com/question/{id}/answers）
  - 搜索接口需要 x-zse-96 签名 + 登录态，脚本直连不可行，
    Agent 请引导用户用浏览器搜索后投喂链接。
"""

import json
import urllib.request

from .base import Channel

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
_TIMEOUT = 10
_HOT_LIST_API = "https://api.zhihu.com/topstory/hot-list?is_cloud=false&limit=1"


def _hot_list_ok() -> bool:
    """热榜 API 免登录探测：HTTP 200 且返回 JSON 数组即视为可用。"""
    req = urllib.request.Request(_HOT_LIST_API, headers={"User-Agent": _UA})
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            data = json.loads(resp.read())
            return isinstance(data.get("data"), list)
    except Exception:
        return False


class ZhihuChannel(Channel):
    name = "zhihu"
    description = "知乎热榜、问题与回答"
    backends = ["知乎热榜 API"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        from tly_reach.utils.url import host_matches

        return host_matches(url, "zhihu.com", "zhuanlan.zhihu.com")

    def check(self, config=None):
        if _hot_list_ok():
            self.active_backend = self.backends[0]
            return "ok", (
                "知乎热榜 API 可达（免登录，curl 直连）。"
                "问题/回答页用 r.jina.ai 或浏览器读取；搜索需登录 Cookie（z_c）"
            )
        self.active_backend = None
        return "warn", (
            "知乎热榜 API 不可达（可能是网络或接口变动）。"
            "网页版仍可用浏览器/网页直连读取"
        )
