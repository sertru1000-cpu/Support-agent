#!/usr/bin/env python3
"""Clean, end-user-facing web chat for the support companion agent.

This is deliberately separate from ADK's built-in `adk web` developer
console -- that UI is meant for engineers (it exposes session state, raw
events, tool-call traces). This one exposes nothing to the *conversation*
except the reply text -- but it does return a structured `trace` alongside
it, which the side panel renders as an explicit "what happened" view (see
trace_plugin.py and support_agent/trace.py for how it's collected).
"""

import logging
import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger("support_agent.webapp")

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from google.adk.apps import App
from google.adk.events.event import Event
from google.adk.events.event_actions import EventActions
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.genai import types
from pydantic import BaseModel

from support_agent.agent import root_agent
from support_agent.trace import trace_var
from webapp.trace_plugin import TracePlugin

APP_NAME = "support_companion_web"

# SQLite by default -- persists mood history / disclosure state across
# requests to the same running container. NOTE: Cloud Run's filesystem is
# ephemeral across redeploys/cold restarts, so this is "persistent for the
# life of an instance," not durable long-term storage. Point SESSION_DB_URL
# at a real database (e.g. Cloud SQL) for that.
_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
os.makedirs(_DATA_DIR, exist_ok=True)
DATABASE_URL = os.getenv(
    "SESSION_DB_URL", f"sqlite+aiosqlite:///{os.path.join(_DATA_DIR, 'sessions.db')}"
)

session_service = DatabaseSessionService(db_url=DATABASE_URL)
app_def = App(name=APP_NAME, root_agent=root_agent, plugins=[TracePlugin()])
runner = Runner(
    app=app_def,
    session_service=session_service,
    auto_create_session=True,
)

app = FastAPI(title="Support Companion")


class ChatRequest(BaseModel):
    message: str
    session_id: str


class TraceEntry(BaseModel):
    type: str
    label: str
    detail: str = ""


class MoodEntry(BaseModel):
    mood: str
    intensity: int
    note: str = ""


class MoodRequest(BaseModel):
    session_id: str
    mood: str
    intensity: int
    note: str = ""


class ChatResponse(BaseModel):
    reply: str
    trace: list[TraceEntry] = []
    mood_log: list[MoodEntry] = []
    breathing_phase: str | None = None


# Matches the language-independent phase tag the root agent is instructed to
# prepend to a breathing-pacing message (see ROOT_INSTRUCTION). Stripping it
# here, server-side, keeps the tag out of the reply regardless of how the
# frontend renders it, and means phase detection doesn't depend on matching
# English breathing keywords in whatever language the model replies in.
# NOT anchored to the start of the string: despite being told to make it the
# very first character, the model sometimes writes a lead-in like "Great,
# let's begin." before the tag. Searching the first stretch of the reply
# (rather than requiring position 0) and removing the tag from wherever it
# lands is what actually keeps it from leaking into the visible message.
_BREATH_TAG_RE = re.compile(
    r"[\s*_]*\[\[breath:(in|hold|out)\]\][\s*_]*\n?", re.IGNORECASE
)
_BREATH_TAG_SEARCH_WINDOW = 200

# Fallback only: LLM instruction-following isn't 100% reliable, so if the
# model skips the tag, fall back to matching English breathing keywords in
# the reply text. This only helps for English conversations -- there's no
# language-agnostic substitute for the tag -- but it's better than nothing
# and restores the behavior this project shipped with before the tag existed.
_BREATH_FALLBACK_RE = re.compile(
    r"\bhold\b|breathe in|inhale|breathe out|exhale", re.IGNORECASE
)


def _guess_breathing_phase_fallback(reply: str) -> str | None:
    match = _BREATH_FALLBACK_RE.search(reply)
    if not match:
        return None
    token = match.group(0).lower()
    if "hold" in token:
        return "hold"
    if "in" in token or "inhale" in token:
        return "in"
    return "out"


def _extract_breathing_phase(reply: str) -> tuple[str, str | None]:
    match = _BREATH_TAG_RE.search(reply[:_BREATH_TAG_SEARCH_WINDOW])
    if match:
        cleaned = reply[: match.start()] + reply[match.end():]
        return cleaned.strip(), match.group(1).lower()
    return reply, _guess_breathing_phase_fallback(reply)


async def _get_mood_log(user_id: str, session_id: str) -> list[dict]:
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if session is None:
        return []
    return list(session.state.get("mood_log", []))


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    user_message = types.Content(role="user", parts=[types.Part(text=req.message)])
    reply_parts: list[str] = []

    token = trace_var.set([])
    model_failed = False
    try:
        async for event in runner.run_async(
            user_id=req.session_id,
            session_id=req.session_id,
            new_message=user_message,
        ):
            if (
                event.author == root_agent.name
                and event.is_final_response()
                and event.content
                and event.content.parts
            ):
                reply_parts.extend(p.text for p in event.content.parts if p.text)
    except Exception as exc:  # noqa: BLE001 -- surfaced to the user as a graceful reply
        model_failed = True
        logger.exception("run_async failed")
        trace_var.get().append(
            {
                "type": "error",
                "label": "Model call failed",
                "detail": f"{type(exc).__name__}: {str(exc)[:300]}",
            }
        )
    finally:
        trace = trace_var.get() or []
        trace_var.reset(token)

    reply = "".join(reply_parts).strip()
    if not reply:
        if model_failed:
            reply = (
                "Sorry, I'm having trouble reaching the AI model right now "
                "-- this looks like a backend/configuration issue on my end, "
                "not something wrong with your message. Please let the "
                "person running this know, or try again shortly."
            )
        else:
            reply = (
                "Sorry, I couldn't process that just now. "
                "Please try sending your message again."
            )
    reply, breathing_phase = _extract_breathing_phase(reply)
    mood_log = await _get_mood_log(req.session_id, req.session_id)
    return ChatResponse(
        reply=reply, trace=trace, mood_log=mood_log, breathing_phase=breathing_phase
    )


@app.post("/api/mood", response_model=ChatResponse)
async def log_mood(req: MoodRequest) -> ChatResponse:
    """Deterministically logs a mood entry (emoji picker), bypassing the LLM.

    Unlike the conversational path -- where the model *decides* whether to
    call log_mood_entry -- this always succeeds, so the mood chart in the
    UI never depends on the model choosing to log anything.
    """
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=req.session_id, session_id=req.session_id
    )
    if session is None:
        session = await session_service.create_session(
            app_name=APP_NAME, user_id=req.session_id, session_id=req.session_id
        )

    log = list(session.state.get("mood_log", []))
    intensity = max(1, min(10, req.intensity))
    log.append({"mood": req.mood, "intensity": intensity, "note": req.note})

    event = Event(
        invocation_id=f"mood-checkin-{uuid.uuid4()}",
        author="user",
        actions=EventActions(state_delta={"mood_log": log}),
    )
    await session_service.append_event(session, event)

    return ChatResponse(
        reply=f"Logged: {req.mood} ({intensity}/10).",
        trace=[
            TraceEntry(
                type="tool_call",
                label="Mood check-in (emoji picker)",
                detail=f"mood={req.mood!r}, intensity={intensity}",
            )
        ],
        mood_log=log,
    )


STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    # Cloud Run injects PORT and expects the server to bind 0.0.0.0; local
    # dev falls back to 127.0.0.1:8080 when neither is set.
    host = "0.0.0.0" if os.getenv("PORT") else "127.0.0.1"
    port = int(os.getenv("PORT", "8080"))
    uvicorn.run(app, host=host, port=port)
