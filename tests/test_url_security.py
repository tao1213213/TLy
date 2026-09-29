"""Credential-bearing channels must reject lookalike or disguised hosts."""

import pytest

from tly_reach.channels.bilibili import BilibiliChannel
from tly_reach.channels.douyin import DouyinChannel
from tly_reach.channels.kuaishou import KuaishouChannel
from tly_reach.channels.xiaohongshu import XiaoHongShuChannel
from tly_reach.channels.zhihu import ZhihuChannel
from tly_reach.utils.url import host_matches


@pytest.mark.parametrize(
    ("channel", "valid_url"),
    [
        (XiaoHongShuChannel(), "https://www.xiaohongshu.com/explore/1"),
        (XiaoHongShuChannel(), "https://xhslink.com/a/1"),
        (BilibiliChannel(), "https://www.bilibili.com/video/BV1"),
        (BilibiliChannel(), "https://b23.tv/abc"),
        (ZhihuChannel(), "https://www.zhihu.com/question/1"),
        (ZhihuChannel(), "https://zhuanlan.zhihu.com/p/1"),
        (DouyinChannel(), "https://www.douyin.com/video/1"),
        (DouyinChannel(), "https://v.douyin.com/abc/"),
        (KuaishouChannel(), "https://www.kuaishou.com/short-video/1"),
        (KuaishouChannel(), "https://v.kuaishou.com/abc"),
    ],
)
def test_credential_channels_accept_exact_hosts_and_subdomains(channel, valid_url):
    assert channel.can_handle(valid_url)


@pytest.mark.parametrize(
    ("channel", "malicious_url"),
    [
        (XiaoHongShuChannel(), "https://xiaohongshu.com.evil.test/explore/1"),
        (XiaoHongShuChannel(), "https://xiaohongshu.com@evil.test/explore/1"),
        (BilibiliChannel(), "https://bilibili.com.evil.test/video/BV1"),
        (BilibiliChannel(), "https://b23.tv@evil.test/abc"),
        (ZhihuChannel(), "https://zhihu.com.evil.test/question/1"),
        (ZhihuChannel(), "https://zhihu.com@evil.test/question/1"),
        (DouyinChannel(), "https://douyin.com.evil.test/video/1"),
        (DouyinChannel(), "https://douyin.com@evil.test/video/1"),
        (KuaishouChannel(), "https://kuaishou.com.evil.test/short-video/1"),
        (KuaishouChannel(), "https://kuaishou.com@evil.test/short-video/1"),
    ],
)
def test_credential_channels_reject_lookalikes_and_userinfo(channel, malicious_url):
    assert not channel.can_handle(malicious_url)


@pytest.mark.parametrize(
    ("channel", "subdomain_url", "port_url"),
    [
        (
            ZhihuChannel(),
            "https://zhuanlan.zhihu.com/p/1",
            "https://www.zhihu.com:443/question/1",
        ),
        (
            DouyinChannel(),
            "https://v.douyin.com/abc/",
            "https://www.douyin.com:443/video/1",
        ),
        (
            KuaishouChannel(),
            "https://v.kuaishou.com/abc",
            "https://www.kuaishou.com:443/short-video/1",
        ),
        (
            BilibiliChannel(),
            "https://www.bilibili.com/video/BV1",
            "https://b23.tv:443/abc",
        ),
    ],
)
def test_fixed_domain_channels_accept_subdomains_and_explicit_ports(
    channel, subdomain_url, port_url
):
    assert channel.can_handle(subdomain_url)
    assert channel.can_handle(port_url)


@pytest.mark.parametrize(
    ("channel", "official_domain"),
    [
        (ZhihuChannel(), "zhihu.com"),
        (DouyinChannel(), "douyin.com"),
        (KuaishouChannel(), "kuaishou.com"),
        (BilibiliChannel(), "bilibili.com"),
    ],
)
def test_fixed_domain_channels_reject_suffix_lookalikes_and_userinfo(
    channel, official_domain
):
    assert not channel.can_handle(f"https://{official_domain}.evil.test/path")
    assert not channel.can_handle(f"https://{official_domain}@evil.test/path")
    assert not channel.can_handle(f"https://user:pass@{official_domain}/path")


@pytest.mark.parametrize(
    "malicious_url",
    [
        "https://x.com:not-a-port/path",
        "https://x.com:65536/path",
        "https://x.com:-1/path",
        "https://x.com:999999999999/path",
    ],
)
def test_host_matches_rejects_invalid_ports(malicious_url):
    assert not host_matches(malicious_url, "x.com")
