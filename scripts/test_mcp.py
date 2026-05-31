"""离线测试三个 MCP Server 的工具（无需 LLM API Key）。"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_server(name: str, script: str) -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(PROJECT_ROOT / script)],
        cwd=str(PROJECT_ROOT),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            tool_names = [t.name for t in tools.tools]
            print(f"[{name}] tools: {tool_names}")


async def main() -> None:
    servers = [
        ("weather-travel", "mcp_servers/weather_server.py"),
        ("document", "mcp_servers/document_server.py"),
        ("course", "mcp_servers/course_server.py"),
    ]
    for name, script in servers:
        await test_server(name, script)
    print("All MCP servers OK.")


if __name__ == "__main__":
    asyncio.run(main())
