"""AI-identity disclosure (security/transparency feature).

The user must be told, in the very first assistant turn of a session, that
they are talking to an AI and not a licensed clinician. This is enforced
as an `after_model_callback` on the root agent so the exact sentence is
prepended to the model's own first reply -- it does not depend on the
model choosing to mention it.
"""

from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_response import LlmResponse

from .trace import record

DISCLOSURE_TEXT = (
    "Just so you know up front: I'm an AI support companion, not a "
    "licensed therapist, doctor, or crisis counselor, and this isn't a "
    "substitute for professional care."
)


def ensure_ai_disclosure(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> Optional[LlmResponse]:
    """after_model_callback: prepends the disclosure to the first reply only."""
    if callback_context.state.get("disclosed"):
        return None

    callback_context.state["disclosed"] = True

    if not llm_response.content or not llm_response.content.parts:
        return None

    for part in llm_response.content.parts:
        if part.text:
            part.text = f"{DISCLOSURE_TEXT}\n\n{part.text}"
            record(
                "disclosure",
                "AI disclosure prepended",
                "First reply of this session; disclosure sentence added automatically.",
            )
            return llm_response

    return None
