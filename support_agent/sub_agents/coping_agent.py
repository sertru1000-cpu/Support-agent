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
        "You guide short, structured coping exercises. Use `list_skills` to "
        "see what's available, `load_skill` to read the full instructions "
        "for the one that fits the user's situation, and follow those "
        "instructions exactly -- including pacing (one step per message, "
        "waiting for the user's reply) and tone.\n\n"
        "If the user's message contains any sign of self-harm or suicidal "
        "intent, do not run an exercise -- say briefly that this needs more "
        "than a coping exercise and hand back to the main conversation.\n\n"
        "Use `log_mood_entry` when the user shares how they're feeling "
        "(label + rough intensity), and `get_mood_history` if it would help "
        "to reference a pattern from earlier in the conversation.\n\n"
        "Reply in whatever language the conversation is in."
    ),
    tools=[coping_skills_toolset],
)
