#!/usr/bin/env python3
"""Quick manual check that the MCP server responds correctly.

Connects to mcp_server/server.py over real stdio MCP (not mocked),
lists its tools, and calls each one once.

Usage: python3 mcp_server/test_client.py
"""

import asyncio
import os

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.py")


async def main():
    params = StdioServerParameters(command="python3", args=[SERVER_PATH])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("Tools available:", [t.name for t in tools.tools])
            print()

            hotlines = await session.call_tool("list_crisis_hotlines", {"country": "US"})
            print("list_crisis_hotlines(US):")
            print(hotlines.content[0].text)
            print()

            topics = await session.call_tool("list_self_help_topics", {})
            print("list_self_help_topics():")
            print(topics.content[0].text)
            print()

            resource = await session.call_tool(
                "find_self_help_resource", {"topic": "anxiety"}
            )
            print("find_self_help_resource('anxiety'):")
            print(resource.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
