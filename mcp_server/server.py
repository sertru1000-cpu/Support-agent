#!/usr/bin/env python3
"""Standalone MCP server exposing crisis-line and self-help lookups.

Runs as a plain stdio MCP server so it can be used by any MCP-compatible
client, not just this project's ADK agent -- that's the point of using MCP
here rather than a plain in-process function: the resource lookup is a
reusable capability, decoupled from the agent framework that consumes it.

Run directly to smoke-test: `python3 mcp_server/server.py`
"""

import os
import sys

# Allow running this file directly (as a subprocess) while still importing
# the sibling `support_agent` package for the shared static data.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from support_agent.resources_data import CRISIS_HOTLINES, SELF_HELP_RESOURCES

mcp = FastMCP(
    "psych-support-resources",
    instructions=(
        "Static, curated lookups for crisis hotlines and self-help "
        "resource summaries. Does not call any external network service, "
        "so results are limited to the bundled directory."
    ),
)


@mcp.tool()
def list_crisis_hotlines(country: str = "RU") -> dict:
    """Lists free crisis/support hotlines for a country plus international options.

    Args:
        country: ISO-ish country code known to the directory (currently
            just "RU"). Unknown codes still return the international list.

    Returns:
        A dict with "country_hotlines" and "international_hotlines" lists,
        each entry having "name" and "contact".
    """
    return {
        "country_hotlines": CRISIS_HOTLINES.get(country.upper(), []),
        "international_hotlines": CRISIS_HOTLINES["INTL"],
    }


@mcp.tool()
def list_self_help_topics() -> dict:
    """Lists the self-help topics this server has resource summaries for.

    Returns:
        A dict with a "topics" list of short topic keys, e.g. "anxiety".
    """
    return {"topics": list(SELF_HELP_RESOURCES.keys())}


@mcp.tool()
def find_self_help_resource(topic: str) -> dict:
    """Looks up a short, non-clinical self-help summary for a topic.

    Args:
        topic: One of the keys returned by list_self_help_topics, e.g.
            "anxiety", "sleep", "grief", "burnout", "relationships".

    Returns:
        A dict with "found" (bool) and, if found, "title" and "summary".
    """
    entry = SELF_HELP_RESOURCES.get(topic.lower())
    if not entry:
        return {"found": False, "available_topics": list(SELF_HELP_RESOURCES.keys())}
    return {"found": True, **entry}


if __name__ == "__main__":
    mcp.run()
