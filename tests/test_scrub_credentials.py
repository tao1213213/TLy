"""Secrets embedded in URLs must not reach user-facing diagnostics."""

import sys
from types import SimpleNamespace

import pytest

from tly_reach import cookie_extract
from tly_reach.utils.text import scrub_url_credentials


def test_scrubs_userinfo_and_sensitive_query_values():
    raw = (
        "proxy http://user:pass@proxy.example:8080 failed; "
        "upstream https://api.example.test/path?access_token=secret"
        "&page=2&api_key=another-secret"
    )

    scrubbed = scrub_url_credentials(raw)

    assert "user:pass" not in scrubbed
    assert "secret" not in scrubbed
    assert "another-secret" not in scrubbed
    assert "http://***@proxy.example:8080" in scrubbed
    assert "access_token=***" in scrubbed
    assert "page=2" in scrubbed
    assert "api_key=***" in scrubbed


def test_scrubs_multiple_schemes_and_fragment_tokens():
    raw = (
        "socks5://token@host:1080 "
        "https://example.test/#auth_token=fragment-secret"
    )

    scrubbed = scrub_url_credentials(ValueError(raw))

    assert scrubbed == (
        "socks5://***@host:1080 "
        "https://example.test/#auth_token=***"
    )


def test_scrubs_bare_user_password_host_diagnostics():
    raw = "proxy handshake for user:pass@proxy.test failed"
    assert scrub_url_credentials(raw) == "proxy handshake for ***@proxy.test failed"


def test_leaves_non_secret_urls_and_plain_text_unchanged():
    raw = "See https://example.test/search?q=python&page=2 after timeout"
    assert scrub_url_credentials(raw) == raw


@pytest.mark.parametrize(
    "channel_name",
    ["zhihu", "douyin", "kuaishou"],
)
def test_channel_health_messages_survive_probe_failures(
    channel_name, monkeypatch
):
    """探测函数抛错/失败时 check() 不得崩溃，且返回合法状态。"""
    import urllib.error

    from tly_reach.channels import get_channel

    def fail(*_args, **_kwargs):
        raise urllib.error.URLError(
            "proxy http://user:pass@proxy.test:8080 refused"
        )

    monkeypatch.setattr("urllib.request.urlopen", fail)

    channel = get_channel(channel_name)
    status, message = channel.check()

    assert status in ("ok", "warn", "off", "error")
    assert "user:pass" not in message


def test_browser_backend_errors_scrub_url_secrets(monkeypatch):
    def chrome(_domains):
        raise RuntimeError(
            "failed via http://user:pass@proxy.test "
            "https://api.test/?token=top-secret"
        )

    fake_rookiepy = SimpleNamespace(
        chrome=chrome,
        firefox=lambda domains: [],
        edge=lambda domains: [],
        brave=lambda domains: [],
        opera=lambda domains: [],
    )
    monkeypatch.setitem(sys.modules, "rookiepy", fake_rookiepy)

    with pytest.raises(RuntimeError) as error:
        cookie_extract.extract_all("chrome", platform="zhihu")

    message = str(error.value)
    assert "user:pass" not in message
    assert "top-secret" not in message
    assert "***" in message
