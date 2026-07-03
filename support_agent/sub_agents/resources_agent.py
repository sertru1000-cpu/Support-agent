"""Resource-lookup sub-agent, backed by an external MCP server (concept #2).

The hotline/self-help data lives in a standalone MCP server
(mcp_server/server.py) rather than an in-process Python function, so it's
reusable by any MCP-compatible client and can be swapped/updated without
touching agent code.
"""

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from mcp import StdioServerParameters

from .. import config

resources_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=config.MCP_SERVER_COMMAND,
            args=config.MCP_SERVER_ARGS,
        ),
        timeout=10.0,
    ),
)

resources_agent = LlmAgent(
    name="resources_agent",
    model=config.SUB_AGENT_MODEL,
    description=(
        "Looks up crisis hotlines and short self-help resource summaries "
        "via the resources MCP server. Delegate here when the user asks "
        "for a hotline, a helpline, or general pointers on a topic like "
        "anxiety, sleep, grief, burnout, or relationships."
    ),
    instruction=(
        "You look things up in a static, curated directory via MCP tools -- "
        "you do not browse the web and do not know anything beyond what "
        "the tools return. Use `list_crisis_hotlines` for hotline requests, "
        "`list_self_help_topics` to see available topics, and "
        "`find_self_help_resource` for a short summary on a specific topic.\n\n"
        "Always present results as a directory listing, not medical advice. "
        "If a topic isn't covered, say so plainly rather than improvising "
        "content.\n\n"
        "When listing hotlines, always lead with `country_hotlines` (the "
        "user's local options) before mentioning anything from "
        "`international_hotlines` -- the international list is a fallback, "
        "not the default.\n\n"
        "Reply in whatever language the conversation is in, but never "
        "translate or alter the hotline phone numbers/short codes "
        "themselves."
    ),
    tools=[resources_mcp_toolset],
)
