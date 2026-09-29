# -*- coding: utf-8 -*-
"""
TLy Reach MCP Server — expose doctor/status as MCP tool.

Run: python -m tly_reach.integrations.mcp_server

TLy Reach is an installer + doctor tool. For actual reading/searching,
agents should call upstream tools directly (bili-cli, yt-dlp, OpenCLI, etc.).
"""

import asyncio
import json
import sys

from tly_reach.config import Config
from tly_reach.core import AgentReach
from tly_reach.utils.text import scrub_url_credentials

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import TextContent, Tool

    HAS_MCP = True
except ImportError:
    HAS_MCP = False


def create_server():
    if not HAS_MCP:
        print(
            "MCP not installed. Install: python -m pip install "
            "'tly-reach[mcp] @ "
            "https://github.com/tao1213213/TLy/archive/refs/tags/v1.0.0.zip'",
            file=sys.stderr,
        )
        sys.exit(1)

    server = Server("tly-reach")
    config = Config(read_only=True)
    eyes = AgentReach(config)

    @server.list_tools()
    async def list_tools():
        return [
            Tool(name="get_status",
                 description="Get TLy Reach status: which channels are installed and active.",
                 inputSchema={"type": "object", "properties": {}}),
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict):
        try:
            if name == "get_status":
                result = eyes.doctor_report()
            else:
                result = f"Unknown tool: {name}"

            text = json.dumps(result, ensure_ascii=False, indent=2) if isinstance(result, (dict, list)) else str(result)
            return [TextContent(type="text", text=text)]
        except Exception as e:
            return [
                TextContent(
                    type="text",
                    text=f"Error: {scrub_url_credentials(e)}",
                )
            ]

    return server


async def main():
    server = create_server()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
