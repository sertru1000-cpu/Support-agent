"""Lightweight "what's happening under the hood" trace recorder.

A ContextVar, not a hard dependency: guardrails.py and disclosure.py call
record() unconditionally. When nothing has set the context var (e.g.
running via `adk run` / `adk web`, which don't know about this), record()
is a silent no-op. The webapp sets it per-request so its side panel can
show a structured trace of that turn.
"""

import contextvars
from typing import Any, Optional

trace_var: contextvars.ContextVar[Optional[list]] = contextvars.ContextVar(
    "support_agent_trace", default=None
)


def record(kind: str, label: str, detail: str = "") -> None:
    trace = trace_var.get()
    if trace is None:
        return
    trace.append({"type": kind, "label": label, "detail": detail})
