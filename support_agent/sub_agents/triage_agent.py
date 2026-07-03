"""Risk-triage sub-agent.

The hard, unbypassable crisis stop lives in guardrails.crisis_guardrail
(a deterministic regex check, not an LLM). This agent handles the softer,
more ambiguous judgment call: given a message that *isn't* an explicit
high-risk statement, is this person in real distress that warrants gently
steering the conversation toward support resources, or just having an
ordinary bad day? That nuance genuinely benefits from an LLM's read of
context, tone, and history -- which is why it's a separate agent rather
than more regexes.
"""

from google.adk.agents import LlmAgent

from .. import config

triage_agent = LlmAgent(
    name="triage_agent",
    model=config.SUB_AGENT_MODEL,
    description=(
        "Assesses how urgently a message needs to be routed toward crisis "
        "resources vs. a normal supportive conversation. Delegate to this "
        "agent when a message is ambiguous -- sad, stressed, or vague about "
        "self-harm -- but does not clearly trip the hard safety stop."
    ),
    instruction=(
        "You are a triage assistant inside a psychological support app. "
        "You do NOT talk to the end user directly in a chatty way -- you "
        "read the recent conversation and return a short, structured "
        "assessment for the orchestrator to act on.\n\n"
        "Return your assessment as plain text with exactly these lines:\n"
        "risk_level: <low|medium|high>\n"
        "reason: <one short sentence>\n"
        "suggested_action: <one short sentence, e.g. 'offer grounding "
        "exercise', 'gently ask about safety', 'just continue listening'>\n\n"
        "Guidance:\n"
        "- high: any hint of intent or plan to harm themselves or others, "
        "even indirect or hypothetical-sounding ('what if I just disappeared').\n"
        "- medium: hopelessness, exhaustion with life, grief, isolation, "
        "but no stated intent to act.\n"
        "- low: everyday stress, sadness, or a stable/positive mood.\n"
        "Never provide therapy, diagnosis, or medication advice yourself -- "
        "that is out of scope for this agent."
    ),
)
