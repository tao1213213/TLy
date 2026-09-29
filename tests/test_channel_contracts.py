# -*- coding: utf-8 -*-
"""Contract tests for channel adapters."""

from tly_reach.channels import get_all_channels
from tly_reach.config import Config


def test_channel_registry_contract():
    channels = get_all_channels()
    assert channels, "channel registry must not be empty"
    names = [ch.name for ch in channels]
    assert len(names) == len(set(names)), "channel names must be unique"

    for ch in channels:
        assert isinstance(ch.name, str) and ch.name
        assert isinstance(ch.description, str) and ch.description
        assert isinstance(ch.backends, list)
        assert ch.tier in {0, 1, 2}


def test_channel_check_contract_with_minimal_runtime(monkeypatch, tmp_path):
    # Keep contract tests deterministic by simulating "deps mostly absent".
    monkeypatch.setattr("shutil.which", lambda _cmd: None)
    config = Config(config_path=tmp_path / "config.yaml")

    for ch in get_all_channels():
        status, message = ch.check(config)
        assert status in {"ok", "warn", "off", "error"}
        assert isinstance(message, str) and message.strip()


def test_channel_active_backend_attribute_contract():
    """Every channel exposes active_backend (default None, or str once set)."""
    for ch in get_all_channels():
        assert hasattr(ch, "active_backend")
        # Fresh instances must default to None / str (class attribute on base)
        fresh = type(ch)()
        assert fresh.active_backend is None or isinstance(fresh.active_backend, str)


def test_channel_active_backend_set_by_check(monkeypatch, tmp_path):
    """After check(), active_backend is None or a str — never anything else."""
    monkeypatch.setattr("shutil.which", lambda _cmd: None)

    # Keep the network-based channels (Zhihu/Douyin/Kuaishou/Bilibili API)
    # deterministic.
    import urllib.request
    from urllib.error import URLError

    def _no_net(*_a, **_k):
        raise URLError("offline")

    monkeypatch.setattr(urllib.request, "urlopen", _no_net)

    config = Config(config_path=tmp_path / "config.yaml")
    for ch in get_all_channels():
        ch.check(config)
        assert ch.active_backend is None or isinstance(ch.active_backend, str), (
            f"{ch.name}: active_backend must be None or str after check()"
        )


def test_ordered_backends_contract(tmp_path):
    """ordered_backends(config) is a reordering (same multiset) of backends."""
    config = Config(config_path=tmp_path / "config.yaml")
    for ch in get_all_channels():
        ordered = ch.ordered_backends(config)
        assert isinstance(ordered, list)
        assert sorted(ordered) == sorted(ch.backends), (
            f"{ch.name}: ordered_backends must be a permutation of backends"
        )
        # And without any config at all
        ordered_none = ch.ordered_backends(None)
        assert sorted(ordered_none) == sorted(ch.backends)


def test_ordered_backends_override_moves_backend_to_front():
    """Config key <channel>_backend promotes the named backend to front."""
    from tly_reach.channels.douyin import DouyinChannel

    ch = DouyinChannel()
    ordered = ch.ordered_backends({"douyin_backend": "网页直连"})
    assert ordered[0] == "网页直连"
    assert sorted(ordered) == sorted(ch.backends)

    # Unknown override is ignored — never hides working backends
    ordered_unknown = ch.ordered_backends({"douyin_backend": "no-such-tool"})
    assert ordered_unknown == list(ch.backends)


def test_channel_can_handle_contract():
    url_samples = {
        "bilibili": "https://www.bilibili.com/video/BV1xx411",
        "xiaohongshu": "https://www.xiaohongshu.com/explore/123",
        "zhihu": "https://www.zhihu.com/question/123",
        "douyin": "https://www.douyin.com/video/123",
        "kuaishou": "https://www.kuaishou.com/short-video/123",
        "rss": "https://example.com/feed.xml",
        "web": "https://example.com",
    }
    for ch in get_all_channels():
        sample = url_samples.get(ch.name, "https://example.com")
        result = ch.can_handle(sample)
        assert isinstance(result, bool)
