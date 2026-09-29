# -*- coding: utf-8 -*-
"""Tests for channel registry basics and health checks."""

import json
import shutil
import subprocess

import pytest

from tly_reach.backends import OpenCLIStatus
from tly_reach.channels import get_all_channels, get_channel
from tly_reach.channels.bilibili import BilibiliChannel
from tly_reach.channels.xiaohongshu import XiaoHongShuChannel


class TestChannelRegistry:
    def test_get_channel_by_name(self):
        ch = get_channel("bilibili")
        assert ch is not None
        assert ch.name == "bilibili"

    def test_get_unknown_channel_returns_none(self):
        assert get_channel("not-exists") is None

    def test_all_channels_registered(self):
        channels = get_all_channels()
        names = [ch.name for ch in channels]
        assert "web" in names
        assert "bilibili" in names
        assert "xiaohongshu" in names
        assert "zhihu" in names
        assert "douyin" in names
        assert "kuaishou" in names
        assert "rss" in names



class TestXiaoHongShuChannel:
    """多后端选择逻辑：OpenCLI > xiaohongshu-mcp > xhs-cli，第一个完整可用者获胜。"""

    @staticmethod
    def _isolate(monkeypatch, opencli=None, mcp_reachable=False):
        """隔离 OpenCLI / mcp 候选，让测试聚焦目标后端。

        opencli: None 表示未安装；否则传入 (status, message) 二元组。
        """
        import tly_reach.channels.xiaohongshu as xhs_mod

        monkeypatch.setattr(
            XiaoHongShuChannel, "_check_opencli", lambda self: opencli
        )
        monkeypatch.setattr(
            xhs_mod, "_mcp_service_reachable", lambda timeout=3: mcp_reachable
        )

    def test_opencli_bridge_ready_is_unverified(self, monkeypatch):
        monkeypatch.setattr(
            "tly_reach.backends.opencli_status",
            lambda: OpenCLIStatus(
                installed=True,
                extension_connected=True,
                version="1.8.6",
            ),
        )

        status, message = XiaoHongShuChannel()._check_opencli()

        assert status == "warn"
        assert "桥接已连接" in message
        assert "登录态和实际命令未实时验证" in message

    def test_saved_cli_cookie_is_unverified_not_active(
        self, monkeypatch, isolated_home
    ):
        self._isolate(monkeypatch)
        monkeypatch.setattr(shutil, "which", lambda _: "/usr/local/bin/xhs")
        cookie_path = isolated_home / ".xiaohongshu-cli" / "cookies.json"
        cookie_path.parent.mkdir()
        cookie_path.write_text(
            json.dumps(
                {"a1": "explicit", "saved_at": __import__("time").time()}
            ),
            encoding="utf-8",
        )
        monkeypatch.setattr(
            subprocess,
            "run",
            lambda *_args, **_kwargs: pytest.fail(
                "Doctor must not execute xhs status"
            ),
        )

        ch = XiaoHongShuChannel()
        status, msg = ch.check()
        assert status == "warn"
        assert "未实时验证" in msg
        assert ch.active_backend is None

    def test_saved_cli_cookie_refuses_ancestor_symlink(
        self, monkeypatch, isolated_home
    ):
        self._isolate(monkeypatch)
        monkeypatch.setattr(shutil, "which", lambda _: "/usr/local/bin/xhs")
        victim_dir = isolated_home / "victim-xhs"
        victim_dir.mkdir()
        (victim_dir / "cookies.json").write_text(
            json.dumps({"a1": "do-not-read"}),
            encoding="utf-8",
        )
        (isolated_home / ".xiaohongshu-cli").symlink_to(
            victim_dir,
            target_is_directory=True,
        )

        status, message = XiaoHongShuChannel()._check_xhs_cli()

        assert status == "warn"
        assert "符号链接" in message

    def test_reports_warn_when_not_authenticated(self, monkeypatch):
        self._isolate(monkeypatch)
        monkeypatch.setattr(shutil, "which", lambda _: "/usr/local/bin/xhs")

        def fake_run(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 1, "", "ok: false\nerror:\n  code: not_authenticated\n")

        monkeypatch.setattr(subprocess, "run", fake_run)

        ch = XiaoHongShuChannel()
        status, msg = ch.check()
        assert status == "warn"
        assert "Cookie-Editor" in msg
        assert "configure xhs-cookies" in msg
        assert ch.active_backend is None

    def test_reports_off_when_nothing_installed(self, monkeypatch):
        self._isolate(monkeypatch)
        monkeypatch.setattr(shutil, "which", lambda _: None)
        ch = XiaoHongShuChannel()
        status, msg = ch.check()
        assert status == "off"
        # off 指引推荐当代后端，而非停更的 xhs-cli
        assert "opencli" in msg
        assert "xiaohongshu-mcp" in msg
        assert ch.active_backend is None

    def test_opencli_ready_wins_over_cli(self, monkeypatch):
        """OpenCLI 完整可用时按序获胜，即使 xhs-cli 也完整可用。"""
        self._isolate(monkeypatch, opencli=("ok", "OpenCLI 可用（复用浏览器登录态）"))
        monkeypatch.setattr(shutil, "which", lambda _: "/usr/local/bin/xhs")

        def fake_run(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, "ok: true\n", "")

        monkeypatch.setattr(subprocess, "run", fake_run)

        ch = XiaoHongShuChannel()
        status, msg = ch.check()
        assert status == "ok"
        assert ch.active_backend == "OpenCLI"

    def test_opencli_warn_remains_first_when_cli_is_only_unverified(
        self, monkeypatch
    ):
        self._isolate(monkeypatch, opencli=("warn", "扩展未连接"))
        monkeypatch.setattr(shutil, "which", lambda _: "/usr/local/bin/xhs")

        def fake_run(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, "ok: true\n", "")

        monkeypatch.setattr(subprocess, "run", fake_run)

        ch = XiaoHongShuChannel()
        status, msg = ch.check()
        assert status == "warn"
        assert msg == "扩展未连接"
        assert ch.active_backend is None

    def test_mcp_service_wins_when_opencli_absent(
        self, monkeypatch, tmp_path
    ):
        """服务器场景：OpenCLI 未装、mcp 服务可达且 mcporter 已接入 → mcp 获胜。"""
        self._isolate(monkeypatch, mcp_reachable=True)
        monkeypatch.chdir(tmp_path)
        config_path = tmp_path / "config" / "mcporter.json"
        config_path.parent.mkdir()
        config_path.write_text(
            json.dumps(
                {
                    "mcpServers": {"xiaohongshu": {"baseUrl": "http://local"}},
                    "imports": [],
                }
            ),
            encoding="utf-8",
        )

        def fake_which(name):
            return "/usr/local/bin/mcporter" if name == "mcporter" else None

        monkeypatch.setattr(shutil, "which", fake_which)
        monkeypatch.setattr(
            subprocess,
            "run",
            lambda *_args, **_kwargs: pytest.fail(
                "Doctor must not execute mcporter"
            ),
        )

        ch = XiaoHongShuChannel()
        status, msg = ch.check()
        assert status == "warn"
        assert ch.active_backend is None
        assert "未验证登录态" in msg

    def test_mcp_reachable_but_mcporter_unconfigured_warns(
        self, monkeypatch, tmp_path
    ):
        self._isolate(monkeypatch, mcp_reachable=True)
        monkeypatch.chdir(tmp_path)
        config_path = tmp_path / "config" / "mcporter.json"
        config_path.parent.mkdir()
        config_path.write_text(
            json.dumps(
                {
                    "mcpServers": {"exa": {"baseUrl": "https://example.test"}},
                    "imports": [],
                }
            ),
            encoding="utf-8",
        )

        def fake_which(name):
            return "/usr/local/bin/mcporter" if name == "mcporter" else None

        monkeypatch.setattr(shutil, "which", fake_which)

        monkeypatch.setattr(
            subprocess,
            "run",
            lambda *_args, **_kwargs: pytest.fail(
                "Doctor must not execute mcporter"
            ),
        )

        ch = XiaoHongShuChannel()
        status, msg = ch.check()
        assert status == "warn"
        assert "mcporter config add xiaohongshu" in msg
        assert ch.active_backend is None

    def test_mcp_metadata_containing_xiaohongshu_is_not_configured(
        self, monkeypatch, tmp_path
    ):
        """Paths and URLs are not valid server-name health signals."""
        self._isolate(monkeypatch, mcp_reachable=True)
        monkeypatch.chdir(tmp_path)
        config_path = tmp_path / "config" / "mcporter.json"
        config_path.parent.mkdir()
        config_path.write_text(
            json.dumps(
                {
                    "mcpServers": {
                        "unrelated": {
                            "baseUrl": "http://xiaohongshu-project.test/mcp"
                        }
                    },
                    "imports": [],
                }
            ),
            encoding="utf-8",
        )
        monkeypatch.setattr(
            shutil,
            "which",
            lambda name: "/usr/local/bin/mcporter"
            if name == "mcporter"
            else None,
        )
        monkeypatch.setattr(
            subprocess,
            "run",
            lambda *_args, **_kwargs: pytest.fail(
                "Doctor must not execute mcporter"
            ),
        )

        ch = XiaoHongShuChannel()
        status, message = ch.check()

        assert status == "warn"
        assert "未接入" in message
        assert ch.active_backend is None

    def test_all_xhs_auth_hints_exclude_qr_and_automatic_cookie_read(
        self, monkeypatch
    ):
        """XHS remediation must remain on the explicit Cookie-Editor path."""
        self._isolate(monkeypatch)
        monkeypatch.setattr(shutil, "which", lambda _: "/usr/local/bin/xhs")
        monkeypatch.setattr(
            subprocess,
            "run",
            lambda cmd, **kwargs: subprocess.CompletedProcess(
                cmd, 1, "", "not_authenticated"
            ),
        )

        status, message = XiaoHongShuChannel().check()

        assert status == "warn"
        assert "Cookie-Editor" in message
        assert "configure xhs-cookies" in message
        assert "扫码" not in message
        assert "自动从浏览器" not in message

    def test_unverified_cli_override_cannot_hide_working_opencli(
        self, monkeypatch
    ):
        self._isolate(monkeypatch, opencli=("ok", "OpenCLI 可用"))
        monkeypatch.setattr(shutil, "which", lambda _: "/usr/local/bin/xhs")

        def fake_run(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, "ok: true\n", "")

        monkeypatch.setattr(subprocess, "run", fake_run)

        class _Cfg:
            def get(self, key, default=None):
                return "xhs-cli" if key == "xiaohongshu_backend" else default

        ch = XiaoHongShuChannel()
        status, _ = ch.check(_Cfg())
        assert status == "ok"
        assert ch.active_backend == "OpenCLI"


class TestBilibiliChannel:
    """多后端：bili-cli > OpenCLI > 搜索 API。yt-dlp 已退出 B站（412 实锤）。"""

    @staticmethod
    def _isolate(monkeypatch, opencli=None, api_ok=False):
        import tly_reach.channels.bilibili as bilibili_mod
        monkeypatch.setattr(
            bilibili_mod.BilibiliChannel, "_check_opencli", lambda self: opencli
        )
        monkeypatch.setattr(bilibili_mod, "_search_api_ok", lambda: api_ok)

    def test_bili_cli_ok_is_active_backend(self, monkeypatch):
        self._isolate(monkeypatch)
        monkeypatch.setattr(
            shutil, "which",
            lambda cmd: "/usr/local/bin/bili" if cmd == "bili" else None,
        )

        def fake_run(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, "bili, version 0.6.2", "")

        monkeypatch.setattr(subprocess, "run", fake_run)
        from tly_reach.channels.bilibili import BilibiliChannel
        ch = BilibiliChannel()
        status, msg = ch.check()
        assert status == "ok"
        assert "bili-cli 可用" in msg
        assert ch.active_backend == "bili-cli"

    def test_opencli_bridge_ready_is_unverified(self, monkeypatch):
        monkeypatch.setattr(
            "tly_reach.backends.opencli_status",
            lambda: OpenCLIStatus(
                installed=True,
                extension_connected=True,
                version="1.8.6",
            ),
        )

        status, message = BilibiliChannel()._check_opencli()

        assert status == "warn"
        assert "桥接已连接" in message
        assert "实际命令未实时验证" in message

    def test_bili_broken_falls_back_to_api_with_hint_kept(self, monkeypatch):
        """bili 断链 → API 兜底获胜，但重装处方必须保留在消息里。"""
        self._isolate(monkeypatch, api_ok=True)
        monkeypatch.setattr(
            shutil, "which",
            lambda cmd: "/usr/local/bin/bili" if cmd == "bili" else None,
        )

        def fake_run(cmd, **kwargs):
            raise FileNotFoundError(cmd[0])

        monkeypatch.setattr(subprocess, "run", fake_run)
        from tly_reach.channels.bilibili import BilibiliChannel
        ch = BilibiliChannel()
        status, msg = ch.check()
        assert status == "ok"  # 搜索 API 兜底
        assert ch.active_backend == "B站搜索 API"
        assert "备选后端异常" in msg
        assert "pipx reinstall bilibili-cli" in msg

    def test_bili_broken_and_no_fallback_reports_error(self, monkeypatch):
        self._isolate(monkeypatch, api_ok=False)
        monkeypatch.setattr(
            shutil, "which",
            lambda cmd: "/usr/local/bin/bili" if cmd == "bili" else None,
        )

        def fake_run(cmd, **kwargs):
            raise FileNotFoundError(cmd[0])

        monkeypatch.setattr(subprocess, "run", fake_run)
        from tly_reach.channels.bilibili import BilibiliChannel
        ch = BilibiliChannel()
        status, msg = ch.check()
        assert status == "error"
        assert "uv tool install --force bilibili-cli" in msg
        assert ch.active_backend is None

    def test_unverified_opencli_falls_back_to_verified_api(self, monkeypatch):
        self._isolate(
            monkeypatch,
            opencli=("warn", "OpenCLI 桥接已连接但未验证"),
            api_ok=True,
        )
        monkeypatch.setattr(shutil, "which", lambda _: None)
        from tly_reach.channels.bilibili import BilibiliChannel
        ch = BilibiliChannel()
        status, msg = ch.check()
        assert status == "ok"
        assert ch.active_backend == "B站搜索 API"

    def test_unverified_opencli_alone_has_no_active_backend(self, monkeypatch):
        self._isolate(
            monkeypatch,
            opencli=("warn", "OpenCLI 桥接已连接但未验证"),
            api_ok=False,
        )
        monkeypatch.setattr(shutil, "which", lambda _: None)

        ch = BilibiliChannel()
        status, _ = ch.check()

        assert status == "warn"
        assert ch.active_backend is None

    def test_api_only_still_ok_with_install_nudge(self, monkeypatch):
        self._isolate(monkeypatch, api_ok=True)
        monkeypatch.setattr(shutil, "which", lambda _: None)
        from tly_reach.channels.bilibili import BilibiliChannel
        ch = BilibiliChannel()
        status, msg = ch.check()
        assert status == "ok"
        assert ch.active_backend == "B站搜索 API"
        assert "bilibili-cli" in msg

    def test_off_when_everything_unreachable(self, monkeypatch):
        self._isolate(monkeypatch, api_ok=False)
        monkeypatch.setattr(shutil, "which", lambda _: None)
        from tly_reach.channels.bilibili import BilibiliChannel
        ch = BilibiliChannel()
        status, msg = ch.check()
        assert status == "off"
        assert ch.active_backend is None


class TestRSSChannel:
    """can_handle URL patterns + the three check() branches (ok / off / error)."""

    def test_can_handle_feed_urls(self):
        from tly_reach.channels.rss import RSSChannel
        ch = RSSChannel()
        assert ch.can_handle("https://example.com/feed")
        assert ch.can_handle("https://example.com/rss")
        assert ch.can_handle("https://example.com/feed.xml")
        assert ch.can_handle("https://blog.example.com/atom.xml")
        assert ch.can_handle("https://example.com/index.atom")

    def test_can_handle_is_case_insensitive(self):
        from tly_reach.channels.rss import RSSChannel
        ch = RSSChannel()
        assert ch.can_handle("https://example.com/FEED")
        assert ch.can_handle("https://example.com/Atom.XML")

    def test_can_handle_rejects_non_feed_urls(self):
        from tly_reach.channels.rss import RSSChannel
        ch = RSSChannel()
        assert not ch.can_handle("https://github.com/user/repo")
        assert not ch.can_handle("https://example.com/blog/post-1")
        assert not ch.can_handle("https://v2ex.com/t/123")

    def test_check_ok_when_feedparser_importable(self, monkeypatch):
        import sys
        import types

        monkeypatch.setitem(sys.modules, "feedparser", types.ModuleType("feedparser"))
        from tly_reach.channels.rss import RSSChannel
        ch = RSSChannel()
        status, msg = ch.check()
        assert status == "ok"
        assert ch.active_backend == "feedparser"

    def test_check_off_when_feedparser_missing(self, monkeypatch):
        """feedparser not installed → off + pip install prescription."""
        import sys

        # None in sys.modules makes `import feedparser` raise ImportError
        monkeypatch.setitem(sys.modules, "feedparser", None)
        from tly_reach.channels.rss import RSSChannel
        ch = RSSChannel()
        status, msg = ch.check()
        assert status == "off"
        assert "pip install feedparser" in msg
        assert ch.active_backend is None

    def test_check_error_when_import_crashes(self, monkeypatch):
        """Installed but crashes at import time (half-broken install) → error + reinstall prescription."""
        import builtins

        real_import = builtins.__import__

        def crashing_import(name, *args, **kwargs):
            if name == "feedparser":
                raise RuntimeError("broken install")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", crashing_import)
        from tly_reach.channels.rss import RSSChannel
        ch = RSSChannel()
        status, msg = ch.check()
        assert status == "error"
        assert "--force-reinstall" in msg
        assert ch.active_backend is None

    def test_check_failure_resets_stale_active_backend(self, monkeypatch):
        """A previously healthy instance must not keep a stale active_backend."""
        import sys

        from tly_reach.channels.rss import RSSChannel
        ch = RSSChannel()
        ch.active_backend = "feedparser"  # pretend an earlier check() succeeded
        monkeypatch.setitem(sys.modules, "feedparser", None)
        status, _ = ch.check()
        assert status == "off"
        assert ch.active_backend is None
