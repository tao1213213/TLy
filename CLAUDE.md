# CLAUDE.md

## Project

TLy Reach — Python CLI + library that gives AI agents read/search access to Chinese internet platforms.
Positioning: installer + doctor + config tool. NOT a wrapper — after install, agents call upstream tools directly.
Repo: github.com/tao1213213/TLy | License: MIT (fork of Panniantong/Agent-Reach) | Version: 1.0.0

## Commands

- `pip install -e .` — Dev install
- `pytest tests/ -v` — All tests
- `pytest tests/test_cli.py -v` — CLI tests only
- `bash test.sh` — Full integration test (creates venv, installs, runs doctor + channel tests)
- `python -m tly_reach.cli doctor` — Run diagnostics
- `python -m tly_reach.cli install --env=auto` — Auto-configure

## Structure

- `tly_reach/cli.py` — CLI entry point (argparse)
- `tly_reach/core.py` — Core read/search routing logic
- `tly_reach/config.py` — Config management (YAML, env vars)
- `tly_reach/doctor.py` — Diagnostics engine
- `tly_reach/channels/` — One file per platform (bilibili.py, xiaohongshu.py, zhihu.py, douyin.py, kuaishou.py, web.py, rss.py)
- `tly_reach/channels/base.py` — Base channel class (all channels inherit from this)
- `tly_reach/cookie_extract.py` — Least-privilege browser cookie extraction (xhs/bilibili/zhihu)
- `tly_reach/integrations/mcp_server.py` — MCP server integration
- `tly_reach/skill/` — OpenClaw skill files
- `tly_reach/guides/` — Usage guides
- `tests/` — pytest tests

## Conventions

- Python 3.10+ with type hints
- Each channel is a single file in `channels/`, inherits from `Channel`
- Channel contract: must implement `can_handle(url)` and `check(config)` methods
- Use `loguru` for logging, `rich` for CLI output
- Commit format: `type(scope): message` (one commit = one thing)
- All upstream tool calls go through public API/CLI, never hack internals

## Rules

- NEVER modify upstream open source projects' source code
- TLy Reach is a "glue layer" — only route and call, don't reimagine
- Version in THREE places must match: `pyproject.toml`, `__init__.py`, `tests/test_cli.py`
- Always new branch for changes, PR to main, never push to main directly
- Run `pytest tests/ -v` before committing — all tests must pass
- Cookie-based auth (XHS): use Cookie-Editor export method only, no QR scan
- XHS login: Cookie-Editor browser export only (QR will hang)
- Install/update source is LOCKED to this repo's release tags (see docs/install.md)
