# -*- coding: utf-8 -*-
"""Verify credential files written by CLI helpers are owner-only (0o600).

Companion to tests/test_config.py::test_save_creates_file_with_restricted_permissions —
the same threat-model claim ("Cookie/Token only stored locally, 600
permissions") covers these paths.
"""

import json
import os
import stat
import sys

import pytest

from tly_reach.cli import _configure_xhs_cookies


def _owner_only(path: str) -> bool:
    mode = os.stat(path).st_mode
    return not (mode & (stat.S_IRGRP | stat.S_IWGRP | stat.S_IROTH | stat.S_IWOTH))


def _owner_only_dir(path: str) -> bool:
    mode = os.stat(path).st_mode
    return not (
        mode
        & (
            stat.S_IRGRP
            | stat.S_IWGRP
            | stat.S_IXGRP
            | stat.S_IROTH
            | stat.S_IWOTH
            | stat.S_IXOTH
        )
    )


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX perm semantics only")
def test_configure_xhs_cookies_tightens_local_fallback_file(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("shutil.which", lambda name: None if name == "docker" else name)

    cookie_path = tmp_path / ".tly-reach" / "xhs-cookies.json"
    cookie_path.parent.mkdir()
    cookie_path.write_text("[]", encoding="utf-8")
    os.chmod(cookie_path, 0o644)

    _configure_xhs_cookies("web_session=xhs_secret")

    assert _owner_only_dir(str(cookie_path.parent)), "~/.tly-reach must be 0o700"
    assert _owner_only(str(cookie_path)), "existing xhs-cookies.json must be tightened"
    data = json.loads(cookie_path.read_text(encoding="utf-8"))
    assert data[0]["name"] == "web_session"
    assert data[0]["value"] == "xhs_secret"
