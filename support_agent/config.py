"""Runtime configuration for the psychological support agent.

All values are overridable via environment variables (see .env.example)
so the same code runs against any Gemini model without edits.
"""

import os

# Main conversational agent: needs to sound natural and empathetic.
ORCHESTRATOR_MODEL = os.getenv("ORCHESTRATOR_MODEL", "gemini-2.5-flash")

# Sub-agents: triage, coping skills, resource lookup. Cheaper/faster model
# is fine since their tasks are narrow and tool-driven.
SUB_AGENT_MODEL = os.getenv("SUB_AGENT_MODEL", "gemini-2.5-flash")

# Default locale used to pick which crisis hotlines to surface first.
DEFAULT_COUNTRY = os.getenv("SUPPORT_AGENT_COUNTRY", "US")

# Command used to launch the bundled MCP server as a subprocess.
# Overridable so the same agent code works if the server is packaged/invoked
# differently (e.g. inside a container).
MCP_SERVER_COMMAND = os.getenv("MCP_SERVER_COMMAND", "python3")
MCP_SERVER_ARGS = os.getenv(
    "MCP_SERVER_ARGS",
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "mcp_server",
        "server.py",
    ),
).split(",")
