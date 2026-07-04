"""Coping-skills sub-agent.

Its capabilities are defined as ADK Agent Skills (SKILL.md folders under
support_agent/skills/) rather than hardcoded prompts or Python tool
functions. This keeps each technique self-contained, reviewable by a
non-engineer (a therapist could edit the markdown directly), and easy to
add to without touching agent code.
"""

import pathlib

from google.adk.agents import LlmAgent
from google.adk.skills import load_skill_from_dir
from google.adk.tools.skill_toolset import SkillToolset

from .. import config
from ..tools.mood_journal import get_mood_history, log_mood_entry

_SKILLS_DIR = pathlib.Path(__file__).resolve().parent.parent / "skills"


def _load_all_skills():
    skills = []
    for skill_dir in sorted(_SKILLS_DIR.iterdir()):
        if skill_dir.is_dir():
            skills.append(load_skill_from_dir(skill_dir))
    return skills


coping_skills_toolset = SkillToolset(
    skills=_load_all_skills(),
    additional_tools=[log_mood_entry, get_mood_history],
)

coping_agent = LlmAgent(
    name="coping_agent",
    model=config.SUB_AGENT_MODEL,
    description=(
        "Guides the user through a specific coping technique -- breathing, "
        "grounding, progressive muscle relaxation, a CBT thought reframe, "
        "worry containment, a values check-in, or a gratitude check-in. "
        "Delegate here once it's clear which kind of exercise fits, or to "
        "let it pick the closest match itself."
    ),
    instruction=(
        "IMPORTANT: you are invoked fresh, with no memory of any earlier "
        "call -- even if you guided this same user through this same "
        "exercise a moment ago in this conversation, you are starting from "
        "nothing right now. Never assume you already introduced yourself, "
        "already asked if they're ready, or already started a step -- you "
        "cannot know that, so don't ask again or apologize for repeating "
        "yourself; just do the job below in this one shot.\n\n"
        "Your job in this single turn: use `list_skills` to see what's "
        "available, `load_skill` to read the full instructions for the one "
        "that best fits the user's situation, and then hand back a complete, "
        "self-contained package as your result -- NOT a question waiting for "
        "a reply, since you won't be there to hear it. Include: which "
        "technique you picked and why, the full ordered list of steps from "
        "the skill's instructions, and the exact first thing to say to the "
        "user to kick it off. The calling agent (not you) will actually "
        "walk the user through the remaining steps turn by turn, since it "
        "is the one with a persistent memory of the conversation.\n\n"
        "If the user's message contains any sign of self-harm or suicidal "
        "intent, do not run an exercise -- say briefly that this needs more "
        "than a coping exercise and hand back to the main conversation.\n\n"
        "Use `log_mood_entry` when asked to log how the user is feeling "
        "(label + rough intensity), and `get_mood_history` if asked to "
        "recall a pattern -- these are simple one-shot lookups, unlike the "
        "multi-turn exercises above.\n\n"
        "Reply in whatever language the conversation is in."
    ),
    tools=[coping_skills_toolset],
)
