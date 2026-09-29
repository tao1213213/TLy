# -*- coding: utf-8 -*-
"""Regression tests for P0 CLI safety and configuration failures."""

from __future__ import annotations

import io
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

import pytest

import tly_reach.cli as cli


class _MemoryConfig:
    def __init__(self, *args, **kwargs):
        self.data = {}
        self.read_only = kwargs.get("read_only", False)

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value


def test_configure_reads_secret_from_stdin_without_echoing_it(
    monkeypatch, capsys
):
    import tly_reach.config as config_module

    secret = "gsk-secret-from-stdin"
    config = _MemoryConfig()
    monkeypatch.setattr(config_module, "Config", lambda: config)
    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(sys, "stdin", io.StringIO(secret + "\n"))
    monkeypatch.setattr(
        sys,
        "argv",
        ["tly-reach", "configure", "groq-key", "--stdin"],
    )

    cli.main()

    assert config.data["groq_api_key"] == secret
    output = capsys.readouterr()
    assert secret not in output.out
    assert secret not in output.err


def test_configure_uses_hidden_prompt_when_no_value_is_given(
    monkeypatch, capsys
):
    import getpass

    import tly_reach.config as config_module

    class TtyInput(io.StringIO):
        def isatty(self):
            return True

    secret = "sk-secret-from-prompt"
    config = _MemoryConfig()
    monkeypatch.setattr(config_module, "Config", lambda: config)
    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(sys, "stdin", TtyInput())
    monkeypatch.setattr(getpass, "getpass", lambda _prompt: secret)
    monkeypatch.setattr(
        sys,
        "argv",
        ["tly-reach", "configure", "openai-key"],
    )

    cli.main()

    assert config.data["openai_api_key"] == secret
    output = capsys.readouterr()
    assert secret not in output.out
    assert secret not in output.err


def test_setup_uses_hidden_prompts_for_secrets(monkeypatch, capsys):
    import getpass
    import shutil

    import tly_reach.config as config_module

    proxy_secret = "http://user:pass@proxy.example:8080"
    groq_secret = "gsk-secret-from-setup"
    openai_secret = "sk-secret-from-setup"
    secrets = iter([proxy_secret, groq_secret, openai_secret])
    prompts = []
    config = _MemoryConfig()
    config.config_path = Path("/tmp/tly-reach-test-config.yaml")

    monkeypatch.setattr(config_module, "Config", lambda: config)
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    monkeypatch.setattr(
        getpass,
        "getpass",
        lambda prompt: prompts.append(prompt) or next(secrets),
    )

    cli._cmd_setup()

    assert config.data["proxy"] == proxy_secret
    assert config.data["bilibili_proxy"] == proxy_secret
    assert config.data["groq_api_key"] == groq_secret
    assert config.data["openai_api_key"] == openai_secret
    assert prompts == [
        "  代理地址 (回车跳过): ",
        "  GROQ_API_KEY (回车跳过): ",
        "  OPENAI_API_KEY (回车跳过): ",
    ]
    output = capsys.readouterr()
    assert proxy_secret not in output.out
    assert proxy_secret not in output.err
    assert groq_secret not in output.out
    assert groq_secret not in output.err
    assert openai_secret not in output.out
    assert openai_secret not in output.err


def test_configure_positional_secret_warns_to_use_safe_input(
    monkeypatch, capsys
):
    import tly_reach.config as config_module

    config = _MemoryConfig()
    monkeypatch.setattr(config_module, "Config", lambda: config)
    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(
        sys,
        "argv",
        ["tly-reach", "configure", "groq-key", "legacy-secret"],
    )

    cli.main()

    assert config.data["groq_api_key"] == "legacy-secret"
    error = capsys.readouterr().err
    assert "deprecated" in error.lower()
    assert "--stdin" in error
    assert "legacy-secret" not in error


def test_configure_rejects_stdin_combined_with_positional_value(
    monkeypatch, capsys
):
    monkeypatch.setattr(
        cli,
        "_cmd_configure",
        lambda _args: pytest.fail("invalid input sources must not configure"),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "tly-reach",
            "configure",
            "groq-key",
            "legacy-secret",
            "--stdin",
        ],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
    assert "--stdin cannot be combined" in capsys.readouterr().err


def test_browser_cookie_import_requires_explicit_platform(monkeypatch):
    """A bare --from-browser must fail before any browser credential access."""
    import tly_reach.config as config_module
    import tly_reach.cookie_extract as cookie_extract

    monkeypatch.setattr(config_module, "Config", _MemoryConfig)
    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(
        cookie_extract,
        "configure_from_browser",
        lambda *_args, **_kwargs: pytest.fail("browser cookie reader must not run"),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["tly-reach", "configure", "--from-browser", "chrome"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2


def test_browser_cookie_import_passes_explicit_platform_and_profile(
    monkeypatch, capsys
):
    """The CLI forwards an allowed minimal-cookie platform and exact profile."""
    import tly_reach.config as config_module
    import tly_reach.cookie_extract as cookie_extract

    captured = {}

    def fake_configure(browser, config, **kwargs):
        captured.update(browser=browser, config=config, **kwargs)
        return [("Zhihu", True, "saved to config.yaml")]

    monkeypatch.setattr(config_module, "Config", _MemoryConfig)
    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(cookie_extract, "configure_from_browser", fake_configure)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "tly-reach",
            "configure",
            "--from-browser",
            "chrome",
            "--platform",
            "zhihu",
            "--profile",
            "Profile 2",
        ],
    )

    cli.main()

    assert captured["browser"] == "chrome"
    assert captured["platform"] == "zhihu"
    assert captured["profile"] == "Profile 2"
    assert "Cookies configured" in capsys.readouterr().out


def test_browser_cookie_import_without_cookie_exits_one(monkeypatch, capsys):
    """An unsuccessful browser import is a CLI failure, not a silent success."""
    import tly_reach.config as config_module
    import tly_reach.cookie_extract as cookie_extract

    monkeypatch.setattr(config_module, "Config", _MemoryConfig)
    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(
        cookie_extract,
        "configure_from_browser",
        lambda *_args, **_kwargs: [
            ("Zhihu", False, "No Zhihu cookies found")
        ],
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "tly-reach",
            "configure",
            "--from-browser",
            "chrome",
            "--platform",
            "zhihu",
        ],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1
    assert "No cookies found" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("platform", "manual_key"),
    [("xiaohongshu", "xhs-cookies")],
)
def test_browser_cookie_import_rejects_cookie_editor_only_platforms(
    monkeypatch, capsys, platform, manual_key
):
    """XHS browser stores are never opened by the automatic importer."""
    import tly_reach.cookie_extract as cookie_extract

    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(
        cookie_extract,
        "configure_from_browser",
        lambda *_args, **_kwargs: pytest.fail("browser cookie reader must not run"),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "tly-reach",
            "configure",
            "--from-browser",
            "chrome",
            "--platform",
            platform,
        ],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
    assert manual_key in capsys.readouterr().err


def test_install_does_not_implicitly_read_browser_cookies(monkeypatch, tmp_path, capsys):
    """Installing a cookie-backed channel prints an explicit command instead."""
    import tly_reach.config as config_module
    import tly_reach.cookie_extract as cookie_extract

    monkeypatch.setattr(config_module, "Config", _MemoryConfig)
    monkeypatch.setattr(
        cli.os.path,
        "expanduser",
        lambda value: value.replace("~", str(tmp_path)),
    )
    monkeypatch.setattr(cli, "_install_system_deps", lambda: None)
    monkeypatch.setattr(cli, "_install_xhs_deps", lambda: None)
    monkeypatch.setattr(cli, "_install_skill", lambda: None)
    monkeypatch.setattr(
        "tly_reach.doctor.check_all",
        lambda _config: {},
    )
    monkeypatch.setattr(
        "tly_reach.doctor.format_report",
        lambda _results: "report",
    )
    monkeypatch.setattr(
        cookie_extract,
        "configure_from_browser",
        lambda *_args, **_kwargs: pytest.fail("install must not read browser cookies"),
    )

    cli._cmd_install(
        Namespace(
            env="local",
            proxy="",
            system=True,
            safe=False,
            dry_run=False,
            channels="xiaohongshu",
        )
    )

    output = capsys.readouterr().out
    assert "configure xhs-cookies" in output
    assert "Importing cookies from browser" not in output


def test_install_rejects_safe_and_system_together(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "_cmd_install",
        lambda _args: pytest.fail("conflicting install modes must not run"),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["tly-reach", "install", "--safe", "--system"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


def test_install_rejects_unknown_channel_before_side_effects(
    monkeypatch, capsys
):
    """A typo in --channels fails before config or system installation starts."""
    import tly_reach.config as config_module

    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(
        config_module,
        "Config",
        lambda *_args, **_kwargs: pytest.fail(
            "Config must not be constructed for an invalid channel"
        ),
    )
    monkeypatch.setattr(
        cli,
        "_install_system_deps",
        lambda: pytest.fail("system dependencies must not be installed"),
    )
    monkeypatch.setattr(
        cli.os,
        "makedirs",
        lambda *_args, **_kwargs: pytest.fail(
            "install directories must not be created"
        ),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "tly-reach",
            "install",
            "--env",
            "local",
            "--channels",
            "zhihu-typo",
        ],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
    assert "zhihu-typo" in capsys.readouterr().err


def test_install_accepts_bilibili_channel_in_dry_run(monkeypatch, capsys):
    monkeypatch.setattr(cli, "_install_system_deps_dryrun", lambda: None)

    cli._cmd_install(
        Namespace(
            env="local",
            proxy="",
            system=True,
            safe=False,
            dry_run=True,
            channels="bilibili",
        )
    )

    assert "Would install optional channels: bilibili" in capsys.readouterr().out


def test_install_all_lists_supported_channels(monkeypatch, capsys):
    monkeypatch.setattr(cli, "_install_system_deps_dryrun", lambda: None)

    cli._cmd_install(
        Namespace(
            env="local",
            proxy="",
            system=True,
            safe=False,
            dry_run=True,
            channels="all",
        )
    )

    install_line = next(
        line
        for line in capsys.readouterr().out.splitlines()
        if "Would install optional channels:" in line
    )
    assert "bilibili" in install_line
    assert "xiaohongshu" in install_line


def test_doctor_never_installs_or_updates_skill(monkeypatch, capsys):
    """A diagnostic command is read-only and must not mutate agent instructions."""
    import tly_reach.config as config_module

    monkeypatch.setattr(config_module, "Config", _MemoryConfig)
    monkeypatch.setattr("tly_reach.doctor.check_all", lambda _config: {})
    monkeypatch.setattr("tly_reach.doctor.format_report", lambda _results: "report")
    monkeypatch.setattr(
        cli,
        "_install_skill",
        lambda *_args, **_kwargs: pytest.fail("doctor must not install skill"),
    )

    cli._cmd_doctor(Namespace(json=False))

    assert "report" in capsys.readouterr().out


def test_watch_uses_read_only_config(monkeypatch, capsys):
    """Scheduled diagnostics must enforce the same no-write boundary as doctor."""
    import tly_reach.config as config_module

    created = []

    class RecordingConfig(_MemoryConfig):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            created.append(self)

    class _Release:
        status_code = 200

        @staticmethod
        def json():
            return {"tag_name": "v0.0.0", "body": ""}

    monkeypatch.setattr(config_module, "Config", RecordingConfig)
    monkeypatch.setattr(
        "tly_reach.doctor.check_all",
        lambda _config: {
            "web": {
                "status": "ok",
                "name": "网页",
                "message": "可用",
                "tier": 0,
                "backends": ["Jina Reader"],
                "active_backend": "Jina Reader",
            }
        },
    )
    monkeypatch.setattr(
        cli,
        "_github_get_with_retry",
        lambda *_args, **_kwargs: (_Release(), None, 1),
    )

    cli._cmd_watch()

    assert len(created) == 1
    assert created[0].read_only is True
    assert "全部正常" in capsys.readouterr().out


def _docker_result(args, returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess(args, returncode, stdout, stderr)


def test_xhs_docker_cookie_copy_succeeds_without_local_os_binding_error(
    monkeypatch, capsys
):
    """The Docker branch must be able to unlink its temporary file."""
    calls = []

    def fake_which(name):
        if name == "docker":
            return "/usr/bin/docker"
        return None

    def fake_run(args, **_kwargs):
        calls.append(args)
        if args[1] == "ps":
            return _docker_result(args, stdout="xiaohongshu-mcp\n")
        if args[1:3] == ["exec", "xiaohongshu-mcp"]:
            return _docker_result(args, stdout="/app/data/cookies.json\n")
        return _docker_result(args)

    monkeypatch.setattr("shutil.which", fake_which)
    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._configure_xhs_cookies("web_session=xhs_secret")

    output = capsys.readouterr().out
    assert "Cookies written to xiaohongshu-mcp:/app/data/cookies.json" in output
    assert "cannot access local variable 'os'" not in output
    assert any(call[1] == "cp" for call in calls)


def test_xhs_docker_cookie_copy_always_removes_temporary_file(monkeypatch, capsys):
    """Failed docker cp must not leave a plaintext cookie file behind."""
    copied_from = []

    def fake_which(name):
        if name == "docker":
            return "/usr/bin/docker"
        return None

    def fake_run(args, **_kwargs):
        if args[1] == "ps":
            return _docker_result(args, stdout="xiaohongshu-mcp\n")
        if args[1:3] == ["exec", "xiaohongshu-mcp"]:
            return _docker_result(args, stdout="/app/data/cookies.json\n")
        if args[1] == "cp":
            copied_from.append(args[2])
            return _docker_result(args, returncode=1, stderr="copy failed")
        return _docker_result(args)

    monkeypatch.setattr("shutil.which", fake_which)
    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._configure_xhs_cookies("web_session=xhs_secret")

    assert copied_from
    assert not Path(copied_from[0]).exists()
    assert "Failed to copy cookies: copy failed" in capsys.readouterr().out


def test_xhs_docker_restart_failure_returns_failure(monkeypatch, capsys):
    """Cookies are not active until the container successfully restarts."""

    def fake_which(name):
        return "/usr/bin/docker" if name == "docker" else None

    def fake_run(args, **_kwargs):
        if args[1] == "ps":
            return _docker_result(args, stdout="xiaohongshu-mcp\n")
        if args[1:3] == ["exec", "xiaohongshu-mcp"]:
            return _docker_result(args, stdout="/app/data/cookies.json\n")
        if args[1] == "restart":
            return _docker_result(
                args,
                returncode=1,
                stderr="no such container",
            )
        return _docker_result(args)

    monkeypatch.setattr("shutil.which", fake_which)
    monkeypatch.setattr(subprocess, "run", fake_run)

    result = cli._configure_xhs_cookies("web_session=xhs_secret")

    output = capsys.readouterr().out
    assert result is False
    assert "Could not restart container" in output
    assert "no such container" in output
    assert "Restart manually" in output
    assert "done" not in output


def test_system_install_uses_ytdlp_first_user_config(
    monkeypatch, tmp_path
):
    """Installer writes the first config directory that real yt-dlp reads."""
    import shutil

    import tly_reach.utils.paths as paths

    monkeypatch.setattr(paths.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv("XDG_CONFIG_HOME")
    monkeypatch.setattr(
        cli.os.path,
        "expanduser",
        lambda value: str(tmp_path / ".legacy-config")
        if value == "~/.config/yt-dlp"
        else value.replace("~", str(tmp_path)),
    )
    monkeypatch.setattr(
        shutil,
        "which",
        lambda name: f"/usr/bin/{name}"
        if name in {"node", "npm", "yt-dlp"}
        else None,
    )

    def fake_run(args, **_kwargs):
        if args[-1:] == ["--version"] and args[0].endswith("yt-dlp"):
            return _docker_result(args, stdout="2026.07.04\n")
        return _docker_result(
            args,
            stdout="/tmp/npm-root\n"
            if args[1:3] == ["root", "-g"]
            else "",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._install_system_deps()

    config_path = tmp_path / ".config" / "yt-dlp" / "config"
    assert config_path.read_text(encoding="utf-8") == "--js-runtimes node\n"
    assert not (tmp_path / ".legacy-config" / "config").exists()


def test_system_install_uses_existing_apt_without_remote_bootstrap(
    monkeypatch,
):
    """Linux installs only from an already-configured apt package manager."""
    import builtins
    import io
    import platform
    import shutil

    commands = []
    system_source_writes = []
    real_open = builtins.open

    def fake_which(name):
        if name == "apt-get":
            return "/usr/bin/apt-get"
        return None

    def fake_open(path, mode="r", *args, **kwargs):
        if str(path).startswith(("/etc/apt/", "/usr/share/keyrings/")):
            system_source_writes.append((str(path), mode))
            return io.StringIO()
        return real_open(path, mode, *args, **kwargs)

    def fake_run(args, **_kwargs):
        commands.append(args)
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.setattr(shutil, "which", fake_which)
    monkeypatch.setattr(builtins, "open", fake_open)
    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._install_system_deps()

    assert commands == [
        ["/usr/bin/apt-get", "update", "-qq"],
        [
            "/usr/bin/apt-get",
            "install",
            "-y",
            "-qq",
            "nodejs",
            "npm",
        ],
    ]
    assert system_source_writes == []


def test_system_install_stops_after_failed_apt_update(monkeypatch, capsys):
    """A failed apt index refresh blocks the package installation step."""
    import platform
    import shutil

    commands = []
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.setattr(
        shutil,
        "which",
        lambda name: "/usr/bin/apt-get" if name == "apt-get" else None,
    )

    def fake_run(args, **_kwargs):
        commands.append(args)
        return subprocess.CompletedProcess(args, 1, stdout="", stderr="failed")

    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._install_system_deps()

    assert commands == [["/usr/bin/apt-get", "update", "-qq"]]
    output = capsys.readouterr().out
    assert "apt-get update failed" in output
    assert "Installed with apt-get" not in output


def test_system_install_uses_brew_and_checks_each_result(monkeypatch, capsys):
    """Homebrew failures are reported per dependency and never as success."""
    import platform
    import shutil

    commands = []
    monkeypatch.setattr(platform, "system", lambda: "Darwin")
    monkeypatch.setattr(
        shutil,
        "which",
        lambda name: "/opt/homebrew/bin/brew" if name == "brew" else None,
    )

    def fake_run(args, **_kwargs):
        commands.append(args)
        return subprocess.CompletedProcess(
            args,
            1,
            stdout="",
            stderr="failed",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._install_system_deps()

    assert commands == [
        ["/opt/homebrew/bin/brew", "install", "node"],
    ]
    output = capsys.readouterr().out
    assert "[!]  Node.js install failed" in output
    assert "✅ Node.js installed" not in output


def test_system_install_stops_undici_setup_when_npm_root_fails(
    monkeypatch, capsys
):
    """A failed discovery step must not trigger a global npm write."""
    import shutil

    commands = []
    monkeypatch.setattr(
        shutil,
        "which",
        lambda name: f"/usr/bin/{name}"
        if name in {"node", "npm", "deno"}
        else None,
    )

    def fake_run(args, **_kwargs):
        commands.append(args)
        return subprocess.CompletedProcess(
            args,
            1,
            stdout="/untrusted/npm-root\n",
            stderr="npm root failed",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._install_system_deps()

    assert commands == [["/usr/bin/npm", "root", "-g"]]
    output = capsys.readouterr().out
    assert "undici installed" not in output
    assert "Could not inspect global npm packages" in output


def test_system_install_does_not_report_failed_undici_as_success(
    monkeypatch, capsys
):
    import shutil

    monkeypatch.setattr(
        shutil,
        "which",
        lambda name: f"/usr/bin/{name}"
        if name in {"node", "npm", "deno"}
        else None,
    )

    def fake_run(args, **_kwargs):
        if args[1:3] == ["root", "-g"]:
            return subprocess.CompletedProcess(
                args,
                0,
                stdout="/missing/npm-root\n",
                stderr="",
            )
        return subprocess.CompletedProcess(
            args,
            1,
            stdout="",
            stderr="install failed",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._install_system_deps()

    output = capsys.readouterr().out
    assert "✅ undici installed" not in output
    assert "undici install failed" in output


def test_install_dry_run_never_suggests_remote_setup_scripts(
    monkeypatch, capsys
):
    import shutil

    monkeypatch.setattr(shutil, "which", lambda _name: None)

    cli._install_system_deps_dryrun()

    output = capsys.readouterr().out
    assert "curl" not in output
    assert "NodeSource" not in output
    assert "apt-get" in output
    assert "brew" in output


@pytest.mark.parametrize(
    "helper",
    [cli._install_system_deps_safe, cli._install_system_deps_dryrun],
)
def test_system_dependency_checks_require_both_node_and_npm(
    monkeypatch, capsys, helper
):
    import shutil

    monkeypatch.setattr(
        shutil,
        "which",
        lambda name: f"/usr/bin/{name}" if name in {"node"} else None,
    )

    helper()

    output = capsys.readouterr().out
    assert "Node.js" in output
    assert "All system dependencies are installed" not in output
    assert "Node.js: already installed" not in output


@pytest.mark.parametrize(
    "yt_dlp_version",
    [None, "2025.10.22", "not-a-stable-version"],
)
def test_system_install_never_writes_unsupported_ytdlp_flag(
    monkeypatch, tmp_path, yt_dlp_version
):
    """A missing, old, or unknown yt-dlp must not receive a fatal option."""
    import shutil

    import tly_reach.utils.paths as paths

    monkeypatch.setattr(paths.sys, "platform", "darwin")
    monkeypatch.setattr(paths.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv("XDG_CONFIG_HOME")

    def fake_which(name):
        if name in {"node", "npm"}:
            return f"/usr/bin/{name}"
        if name == "yt-dlp" and yt_dlp_version is not None:
            return "/usr/bin/yt-dlp"
        return None

    def fake_run(args, **_kwargs):
        if args[-1:] == ["--version"] and args[0].endswith("yt-dlp"):
            return _docker_result(args, stdout=f"{yt_dlp_version}\n")
        return _docker_result(
            args,
            stdout="/tmp/npm-root\n"
            if args[1:3] == ["root", "-g"]
            else "",
        )

    monkeypatch.setattr(shutil, "which", fake_which)
    monkeypatch.setattr(subprocess, "run", fake_run)

    cli._install_system_deps()

    config_path = tmp_path / ".config" / "yt-dlp" / "config"
    assert not config_path.exists()


def test_update_guide_preserves_ytdlp_default_extra():
    """Every documented upgrade path keeps yt-dlp's default/EJS dependencies."""
    guide = (
        Path(__file__).resolve().parents[1] / "docs" / "update.md"
    ).read_text(encoding="utf-8")
    update_line = next(
        line for line in guide.splitlines() if line.startswith("which yt-dlp")
    )

    assert update_line.count("yt-dlp[default]") == 3
    assert "pipx install --force 'yt-dlp[default]'" in update_line


def test_server_xhs_install_never_recommends_qr_or_browser_extraction(
    monkeypatch, capsys
):
    """Project policy requires an explicit Cookie-Editor export for XHS."""
    monkeypatch.setattr(cli, "_detect_environment", lambda: "server")

    cli._install_xhs_deps()

    output = capsys.readouterr().out
    assert "Cookie-Editor" in output
    assert "configure xhs-cookies" in output
    assert "扫码" not in output
    assert "二维码" not in output


def test_configure_usage_does_not_recommend_blocked_xhs_browser_import(
    capsys,
):
    cli._cmd_configure(
        Namespace(
            from_browser=None,
            key=None,
            value=[],
        )
    )

    output = capsys.readouterr().out
    assert "--platform zhihu" in output
    assert "--platform xiaohongshu" not in output


def test_configure_missing_value_exits_one(monkeypatch, capsys):
    """A selected config key without a value must fail at the CLI boundary."""
    import tly_reach.config as config_module

    monkeypatch.setattr(config_module, "Config", _MemoryConfig)
    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(
        sys,
        "argv",
        ["tly-reach", "configure", "zhihu-cookies"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1
    assert "Missing value for zhihu-cookies" in capsys.readouterr().out


def test_profile_rejects_unsupported_browser_before_cookie_backend(
    monkeypatch, capsys
):
    import tly_reach.cookie_extract as cookie_extract

    monkeypatch.setattr(cli, "_configure_logging", lambda _verbose=False: None)
    monkeypatch.setattr(
        cookie_extract,
        "configure_from_browser",
        lambda *_args, **_kwargs: pytest.fail(
            "unsupported profile must fail before browser access"
        ),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "tly-reach",
            "configure",
            "--from-browser",
            "firefox",
            "--platform",
            "zhihu",
            "--profile",
            "default-release",
        ],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
    assert "Chrome/Edge/Brave" in capsys.readouterr().err


def test_missing_profile_is_clean_cli_error_without_traceback(
    monkeypatch, capsys
):
    import tly_reach.config as config_module
    import tly_reach.cookie_extract as cookie_extract

    monkeypatch.setattr(config_module, "Config", _MemoryConfig)
    monkeypatch.setattr(
        cookie_extract,
        "configure_from_browser",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            ValueError(
                "Profile 'secret-profile' not found for chrome; "
                "https://user:pass@example.test/?token=hidden"
            )
        ),
    )

    with pytest.raises(SystemExit) as exc:
        cli._cmd_configure(
            Namespace(
                from_browser="chrome",
                platform="zhihu",
                profile="Missing",
                key=None,
                value=[],
            )
        )

    error = capsys.readouterr().err
    assert exc.value.code == 2
    assert "Traceback" not in error
    assert "user:pass" not in error
    assert "hidden" not in error
    assert "***" in error


def test_install_dry_run_does_not_create_tly_reach_directory(
    isolated_home, monkeypatch
):
    monkeypatch.setattr(cli, "_install_system_deps_dryrun", lambda: None)

    cli._cmd_install(
        Namespace(
            env="local",
            proxy="",
            system=True,
            safe=False,
            dry_run=True,
            channels="",
        )
    )

    assert not (isolated_home / ".tly-reach").exists()
