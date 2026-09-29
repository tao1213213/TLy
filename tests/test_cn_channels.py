# -*- coding: utf-8 -*-
"""Dedicated tests for the Chinese-localized channels: zhihu / douyin / kuaishou.

覆盖三件事：
  - ``can_handle`` 的域名匹配（含子域、短链域名与 lookalike 负例）
  - ``check()`` 在 API 可达 / 不可达时的状态与 active_backend
  - 渠道注册表包含三个新渠道
"""

import json
from unittest.mock import MagicMock, patch

import pytest

from tly_reach.channels import get_all_channels, get_channel
from tly_reach.channels.douyin import DouyinChannel
from tly_reach.channels.kuaishou import KuaishouChannel
from tly_reach.channels.zhihu import ZhihuChannel
from tly_reach.probe import ProbeResult


def _resp(body=b""):
    """A urlopen() return value usable as a context manager."""
    cm = MagicMock()
    cm.__enter__.return_value.read.return_value = body
    cm.__enter__.return_value.status = 200
    return cm


# ── 注册表 ──────────────────────────────────────────────


class TestRegistry:
    def test_registry_contains_cn_channels(self):
        names = [ch.name for ch in get_all_channels()]
        assert "zhihu" in names
        assert "douyin" in names
        assert "kuaishou" in names

    @pytest.mark.parametrize("name", ["zhihu", "douyin", "kuaishou"])
    def test_get_channel_by_name(self, name):
        ch = get_channel(name)
        assert ch is not None
        assert ch.name == name
        assert ch.description  # 描述非空，doctor 报告依赖它


# ── Zhihu ───────────────────────────────────────────────


class TestZhihuChannel:
    def test_can_handle_zhihu_urls(self):
        ch = ZhihuChannel()
        assert ch.can_handle("https://www.zhihu.com/question/123456")
        assert ch.can_handle("https://zhuanlan.zhihu.com/p/123456")
        assert ch.can_handle("https://zhihu.com/topic/ai")

    def test_can_handle_rejects_lookalikes(self):
        ch = ZhihuChannel()
        assert not ch.can_handle("https://zhihu.com.evil.test/question/1")
        assert not ch.can_handle("https://notzhihu.com/question/1")
        assert not ch.can_handle("https://www.douyin.com/video/1")

    def test_check_ok_when_hot_list_api_reachable(self):
        ch = ZhihuChannel()
        payload = json.dumps({"data": [{"target": {"id": 1}}]}).encode("utf-8")
        with patch("urllib.request.urlopen", return_value=_resp(payload)):
            status, message = ch.check()
        assert status == "ok"
        assert ch.active_backend == "知乎热榜 API"
        assert "热榜" in message

    def test_check_warn_when_api_unreachable(self):
        import urllib.error

        ch = ZhihuChannel()
        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("connection refused"),
        ):
            status, message = ch.check()
        assert status == "warn"
        assert ch.active_backend is None
        assert "不可达" in message

    def test_check_warn_when_payload_is_not_a_list(self):
        """返回 200 但结构不对（如风控页）时必须降级为 warn，不能误报 ok。"""
        ch = ZhihuChannel()
        payload = json.dumps({"data": {"unexpected": "shape"}}).encode("utf-8")
        with patch("urllib.request.urlopen", return_value=_resp(payload)):
            status, _message = ch.check()
        assert status == "warn"
        assert ch.active_backend is None


# ── Douyin ──────────────────────────────────────────────


class TestDouyinChannel:
    def test_can_handle_douyin_urls(self):
        ch = DouyinChannel()
        assert ch.can_handle("https://www.douyin.com/video/7345678")
        assert ch.can_handle("https://v.douyin.com/iRNBh5qM/")
        assert ch.can_handle("https://www.iesdouyin.com/share/video/1")

    def test_can_handle_rejects_lookalikes(self):
        ch = DouyinChannel()
        assert not ch.can_handle("https://douyin.com.evil.test/video/1")
        assert not ch.can_handle("https://kuaishou.com/short-video/1")

    def test_check_ok_with_ytdlp_backend(self, monkeypatch):
        monkeypatch.setattr(
            "tly_reach.channels.douyin.probe_command",
            lambda *a, **k: ProbeResult("ok", output="2026.07.04"),
        )
        ch = DouyinChannel()
        status, message = ch.check()
        assert status == "ok"
        assert ch.active_backend == "yt-dlp"
        assert "视频元信息" in message

    def test_check_falls_back_to_web_when_ytdlp_missing(self, monkeypatch):
        monkeypatch.setattr(
            "tly_reach.channels.douyin.probe_command",
            lambda *a, **k: ProbeResult("missing"),
        )
        ch = DouyinChannel()
        with patch("urllib.request.urlopen", return_value=_resp()):
            status, message = ch.check()
        assert status == "ok"
        assert ch.active_backend == "网页直连"
        assert "yt-dlp 未安装" in message

    def test_check_off_when_no_backend_works(self, monkeypatch):
        import urllib.error

        monkeypatch.setattr(
            "tly_reach.channels.douyin.probe_command",
            lambda *a, **k: ProbeResult("missing"),
        )
        ch = DouyinChannel()
        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("offline"),
        ):
            status, message = ch.check()
        assert status == "off"
        assert ch.active_backend is None
        assert "不可达" in message

    def test_check_http_4xx_still_counts_as_reachable(self, monkeypatch):
        """反爬 4xx 说明域名可达，走网页直连兜底，不算网络不通。"""
        import urllib.error

        monkeypatch.setattr(
            "tly_reach.channels.douyin.probe_command",
            lambda *a, **k: ProbeResult("missing"),
        )
        ch = DouyinChannel()

        def raise_403(*_a, **_k):
            raise urllib.error.HTTPError(
                "https://www.douyin.com/", 403, "Forbidden", {}, None
            )

        with patch("urllib.request.urlopen", side_effect=raise_403):
            status, _message = ch.check()
        assert status == "ok"
        assert ch.active_backend == "网页直连"


# ── Kuaishou ────────────────────────────────────────────


class TestKuaishouChannel:
    def test_can_handle_kuaishou_urls(self):
        ch = KuaishouChannel()
        assert ch.can_handle("https://www.kuaishou.com/short-video/3x1")
        assert ch.can_handle("https://v.kuaishou.com/abc123")
        assert ch.can_handle("https://www.chenzhongtech.com/short-video/1")

    def test_can_handle_rejects_lookalikes(self):
        ch = KuaishouChannel()
        assert not ch.can_handle("https://kuaishou.com.evil.test/short-video/1")
        assert not ch.can_handle("https://www.douyin.com/video/1")

    def test_check_ok_with_ytdlp_backend(self, monkeypatch):
        monkeypatch.setattr(
            "tly_reach.channels.kuaishou.probe_command",
            lambda *a, **k: ProbeResult("ok", output="2026.07.04"),
        )
        ch = KuaishouChannel()
        status, message = ch.check()
        assert status == "ok"
        assert ch.active_backend == "yt-dlp"
        assert "视频元信息" in message

    def test_check_falls_back_to_web_when_ytdlp_missing(self, monkeypatch):
        monkeypatch.setattr(
            "tly_reach.channels.kuaishou.probe_command",
            lambda *a, **k: ProbeResult("missing"),
        )
        ch = KuaishouChannel()
        with patch("urllib.request.urlopen", return_value=_resp()):
            status, message = ch.check()
        assert status == "ok"
        assert ch.active_backend == "网页直连"
        assert "yt-dlp 未安装" in message

    def test_check_off_when_no_backend_works(self, monkeypatch):
        import urllib.error

        monkeypatch.setattr(
            "tly_reach.channels.kuaishou.probe_command",
            lambda *a, **k: ProbeResult("missing"),
        )
        ch = KuaishouChannel()
        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("offline"),
        ):
            status, message = ch.check()
        assert status == "off"
        assert ch.active_backend is None
        assert "不可达" in message
