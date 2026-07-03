"""ADK Plugin mirroring every tool/agent boundary into support_agent.trace.

Plugins apply globally across the whole agent tree, and ADK's AgentTool
passes the *same* plugin instances into the nested Runner it spins up for
each sub-agent call (see google.adk.tools.agent_tool.AgentTool.run_async).
That means this single plugin sees not just the root agent's own tool
calls, but also what happens *inside* coping_agent (skill loads) and
resources_agent (MCP calls) -- exactly the "under the hood" detail the
side panel needs, without instrumenting each sub-agent separately.
"""

import json
from typing import Any

from google.adk.agents.base_agent import BaseAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext

from support_agent.trace import record

_AGENT_LABELS = {
    "support_companion": "Support Companion (main agent)",
    "triage_agent": "Triage Agent",
    "coping_agent": "Coping Skills Agent",
    "resources_agent": "Resources Agent",
}

_TOOL_LABELS = {
    "triage_agent": "Delegating to the Triage Agent",
    "coping_agent": "Delegating to the Coping Skills Agent",
    "resources_agent": "Delegating to the Resources Agent",
    "list_skills": "Listing available coping skills",
    "search_skills": "Searching coping skills",
    "load_skill": "Loading a skill's instructions",
    "load_skill_resource": "Loading a skill resource file",
    "run_skill_script": "Running a skill script",
    "log_mood_entry": "Logging a mood entry",
    "get_mood_history": "Reading mood history",
    "list_crisis_hotlines": "MCP server: looking up crisis hotlines",
    "list_self_help_topics": "MCP server: listing self-help topics",
    "find_self_help_resource": "MCP server: looking up a self-help resource",
}


def _short(value: Any, limit: int = 200) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[: limit - 1] + "…"


class TracePlugin(BasePlugin):
    def __init__(self):
        super().__init__(name="trace_plugin")

    async def before_agent_callback(self, *, agent: BaseAgent, callback_context: CallbackContext):
        record("agent_start", _AGENT_LABELS.get(agent.name, agent.name))
        return None

    async def after_agent_callback(self, *, agent: BaseAgent, callback_context: CallbackContext):
        record("agent_end", _AGENT_LABELS.get(agent.name, agent.name))
        return None

    async def before_tool_callback(
        self, *, tool: BaseTool, tool_args: dict, tool_context: ToolContext
    ):
        label = _TOOL_LABELS.get(tool.name, f"Calling tool: {tool.name}")
        record("tool_call", label, _short(tool_args) if tool_args else "")
        return None

    async def after_tool_callback(
        self, *, tool: BaseTool, tool_args: dict, tool_context: ToolContext, result: dict
    ):
        label = _TOOL_LABELS.get(tool.name, tool.name)
        record("tool_result", f"{label} — done", _short(result))
        return None
