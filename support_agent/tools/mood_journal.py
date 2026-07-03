"""Session-scoped mood journal, backed by ADK session state.

Gives the companion agent simple memory across a conversation (and across
sessions, if a persistent SessionService is configured) without a separate
database: entries live under the `mood_log` state key.
"""

from typing import Optional

from google.adk.tools.tool_context import ToolContext


def log_mood_entry(
    mood: str, intensity: int, note: str, tool_context: ToolContext
) -> dict:
    """Records how the user says they are feeling right now.

    Call this whenever the user shares their mood or emotional state, so it
    can be recalled later in the conversation or in a future session.

    Args:
        mood: A short label for the feeling, e.g. "тревога", "грусть",
            "спокойствие".
        intensity: How strong the feeling is, on a 1 (barely there) to
            10 (overwhelming) scale.
        note: One sentence of context the user gave, verbatim or
            paraphrased. Empty string if none was given.
        tool_context: Injected automatically by the framework.

    Returns:
        A confirmation dict with the number of entries logged so far.
    """
    intensity = max(1, min(10, int(intensity)))
    log = list(tool_context.state.get("mood_log", []))
    log.append({"mood": mood, "intensity": intensity, "note": note})
    tool_context.state["mood_log"] = log
    return {"logged": True, "total_entries": len(log)}


def get_mood_history(tool_context: ToolContext) -> dict:
    """Returns every mood entry logged so far in this session.

    Call this when the user asks how they've been feeling lately, or when
    it would help to reflect on a pattern before suggesting a coping skill.

    Args:
        tool_context: Injected automatically by the framework.

    Returns:
        A dict with the list of logged mood entries, oldest first.
    """
    return {"entries": list(tool_context.state.get("mood_log", []))}
