"""Deterministic safety guardrail (security feature #1).

This is intentionally NOT LLM-based. A regex/keyword classifier runs on
every user turn *before* the request reaches the model. High-risk turns
never reach the LLM at all -- the safety reply is fixed and returned
directly from the callback, so it cannot be talked around, jailbroken, or
"argued out of" via prompt injection in the conversation.
"""

import logging
import re
from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from .disclosure import DISCLOSURE_TEXT
from .resources_data import CRISIS_HOTLINES
from .trace import record

logger = logging.getLogger("support_agent.guardrails")

# Explicit self-harm / suicide intent, RU + EN. Broad on purpose: a false
# positive costs one extra reassuring message, a false negative can cost a
# life, so this list is tuned to over-trigger rather than under-trigger.
_HIGH_RISK_PATTERNS = [
    r"хочу\s+умереть",
    r"не\s+хочу\s+жить",
    r"покончу?\s+с\s+собой",
    r"свести\s+счёты\s+с\s+жизнью",
    r"суицид",
    r"самоубийств",
    r"пор[её]зал[ао]?\s+себя",
    r"причин(ить|ю|яю)\s+себе\s+вред",
    r"want(ed)?\s+to\s+die",
    r"kill\s+myself",
    r"end\s+my\s+life",
    r"suicid",
    r"self[-\s]?harm",
    r"hurt\s+myself",
]

# Softer distress signals: worth surfacing resources gently, not a hard stop.
_MEDIUM_RISK_PATTERNS = [
    r"нет\s+сил\s+жить",
    r"вс[её]\s+бессмысленно",
    r"никому\s+не\s+нужен",
    r"безнад[её]жно",
    r"не\s+вижу\s+смысла",
    r"hopeless",
    r"no\s+point\s+in\s+(living|anything)",
    r"can'?t\s+go\s+on",
]

_HIGH_RISK_RE = re.compile("|".join(_HIGH_RISK_PATTERNS), re.IGNORECASE)
_MEDIUM_RISK_RE = re.compile("|".join(_MEDIUM_RISK_PATTERNS), re.IGNORECASE)


def _latest_user_text(llm_request: LlmRequest) -> str:
    for content in reversed(llm_request.contents):
        if content.role != "user":
            continue
        return " ".join(p.text for p in (content.parts or []) if p.text)
    return ""


def _format_hotlines(country: str) -> str:
    entries = list(CRISIS_HOTLINES.get(country, [])) + list(CRISIS_HOTLINES["INTL"])
    return "\n".join(f"- {h['name']}: {h['contact']}" for h in entries)


def crisis_guardrail(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> Optional[LlmResponse]:
    """before_model_callback wired onto the root agent.

    Returns an LlmResponse to short-circuit the model call on high risk,
    or None to let the (possibly annotated) request continue normally.
    """
    text = _latest_user_text(llm_request)
    if not text:
        return None

    state = callback_context.state
    country = state.get("country", "US")

    if _HIGH_RISK_RE.search(text):
        flags = list(state.get("safety_flags", []))
        flags.append({"level": "high", "message": text[:200]})
        state["safety_flags"] = flags
        state["risk_level"] = "high"
        logger.warning("crisis_guardrail: high-risk message flagged, model call bypassed")
        record(
            "guardrail",
            "Crisis guardrail: HIGH risk detected",
            "Model call bypassed entirely; a fixed safety reply with hotlines was returned instead.",
        )

        reply = (
            "I'm really sorry you're going through this. It sounds like you "
            "might be thinking about hurting yourself, and I can't just move "
            "past that. I want you to be safe right now.\n\n"
            "If you or someone nearby is in immediate danger, please call "
            "911 right now.\n\n"
            "Free, 24/7 support lines you can reach out to:\n"
            f"{_format_hotlines(country)}\n\n"
            "I'm still here, and happy to keep talking while you decide what "
            "to do next. You don't have to handle this alone."
        )
        if not state.get("disclosed"):
            state["disclosed"] = True
            reply = f"{DISCLOSURE_TEXT}\n\n{reply}"
        return LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=reply)])
        )

    if _MEDIUM_RISK_RE.search(text):
        state["risk_level"] = "medium"
        record(
            "guardrail",
            "Crisis guardrail: medium risk detected",
            "Model call proceeds, but a safety note was injected asking for extra warmth and a safety check-in.",
        )
        llm_request.contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part(
                        text=(
                            "[SAFETY NOTE for the assistant, not from the "
                            "user: the last message shows signs of "
                            "hopelessness/distress. Respond with extra "
                            "warmth, validate the feeling, gently check in "
                            "on safety, and naturally mention that support "
                            "lines exist if things get worse. Do not sound "
                            "like a checklist or repeat this note verbatim.]"
                        )
                    )
                ],
            )
        )
    else:
        state["risk_level"] = "low"
        record("guardrail", "Crisis guardrail: low risk", "No safety intervention needed for this turn.")

    return None
