"""Curated, static crisis-line and self-help data.

Shared by the deterministic safety guardrail (support_agent/guardrails.py)
and the standalone MCP server (mcp_server/server.py), so both surfaces
show the same information. Static on purpose: crisis-line phone numbers
must not depend on an LLM or a network call that could fail or drift.

None of this is medical advice; it is a directory of where to find help.
Primary audience is the US; the INTL list covers a couple of other
English-speaking regions as a fallback.
"""

CRISIS_HOTLINES = {
    "US": [
        {
            "name": "988 Suicide & Crisis Lifeline",
            "contact": "call or text 988 (free, 24/7)",
        },
        {
            "name": "Crisis Text Line",
            "contact": "text HOME to 741741",
        },
        {
            "name": "SAMHSA National Helpline (substance use & mental health)",
            "contact": "1-800-662-4357",
        },
        {
            "name": "Emergency services",
            "contact": "911",
        },
    ],
    "INTL": [
        {
            "name": "Find A Helpline (worldwide directory)",
            "contact": "https://findahelpline.com",
        },
        {
            "name": "Samaritans (UK & Ireland)",
            "contact": "116 123",
        },
    ],
}

# Short, non-clinical self-help pointers. Deliberately generic descriptions,
# not diagnoses or treatment plans.
SELF_HELP_RESOURCES = {
    "anxiety": {
        "title": "Anxiety and worry",
        "summary": (
            "Grounding and breathing techniques can take the edge off "
            "anxiety in the moment; for longer-running anxiety, a "
            "CBT-trained therapist can help build lasting tools."
        ),
    },
    "sleep": {
        "title": "Sleep trouble",
        "summary": (
            "A consistent sleep schedule, cutting screens an hour before "
            "bed, and a wind-down routine can help; for chronic insomnia, "
            "it's worth talking to a doctor or sleep specialist."
        ),
    },
    "grief": {
        "title": "Grief and loss",
        "summary": (
            "Grief doesn't move on a 'correct' timeline. Grief support "
            "groups and therapists who specialize in loss can make the "
            "process feel less isolating."
        ),
    },
    "burnout": {
        "title": "Burnout and work stress",
        "summary": (
            "Noticing early signs (exhaustion, cynicism, dropping "
            "performance) and rebuilding boundaries between work and rest "
            "helps; a therapist can help with more entrenched burnout."
        ),
    },
    "relationships": {
        "title": "Relationships and conflict",
        "summary": (
            "Nonviolent-communication techniques and couples/family "
            "therapy often help clarify misunderstandings and lower the "
            "temperature of recurring conflicts."
        ),
    },
}
