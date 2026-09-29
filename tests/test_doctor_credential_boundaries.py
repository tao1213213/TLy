"""Doctor must not trigger upstream browser-cookie refresh or persistence."""

from __future__ import annotations

import json
import subprocess
import time

from tly_reach.channels.xiaohongshu import XiaoHongShuChannel


def _forbid_subprocess(*_args, **_kwargs):
    raise AssertionError("credential-backed health checks must not execute upstream CLIs")


def test_xhs_doctor_does_not_create_or_extract_missing_cookies(
    isolated_home, monkeypatch
):
    monkeypatch.setattr(
        "shutil.which",
        lambda name: "/usr/local/bin/xhs" if name == "xhs" else None,
    )
    monkeypatch.setattr(subprocess, "run", _forbid_subprocess)
    monkeypatch.setattr(
        XiaoHongShuChannel,
        "_check_opencli",
        lambda self: None,
    )
    monkeypatch.setattr(
        XiaoHongShuChannel,
        "_check_mcp",
        lambda self: None,
    )

    channel = XiaoHongShuChannel()
    status, message = channel.check()

    assert status == "warn"
    assert channel.active_backend is None
    assert "Cookie-Editor" in message
    assert not (isolated_home / ".xiaohongshu-cli").exists()


def test_xhs_doctor_reports_stale_cookie_without_refresh(
    isolated_home, monkeypatch
):
    cookie_path = isolated_home / ".xiaohongshu-cli" / "cookies.json"
    cookie_path.parent.mkdir(parents=True)
    cookie_path.write_text(
        json.dumps(
            {
                "a1": "explicit-cookie",
                "saved_at": time.time() - 8 * 86400,
            }
        ),
        encoding="utf-8",
    )
    original = cookie_path.read_bytes()
    monkeypatch.setattr(
        "shutil.which",
        lambda name: "/usr/local/bin/xhs" if name == "xhs" else None,
    )
    monkeypatch.setattr(subprocess, "run", _forbid_subprocess)
    monkeypatch.setattr(
        XiaoHongShuChannel,
        "_check_opencli",
        lambda self: None,
    )
    monkeypatch.setattr(
        XiaoHongShuChannel,
        "_check_mcp",
        lambda self: None,
    )

    status, message = XiaoHongShuChannel().check()

    assert status == "warn"
    assert "超过 7 天" in message
    assert cookie_path.read_bytes() == original
