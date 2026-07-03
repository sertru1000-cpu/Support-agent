# Support Companion

An empathetic, multi-agent AI support companion built on Google's Agent Development Kit

| | |
|---|---|
| **Course** | AI Agents Intensive: Vibe Coding — Capstone Project |
| **Track** | Agents for Good |
| **Model backend** | Gemini, via Vertex AI |
| **Framework** | Google Agent Development Kit (ADK) 2.x |
| **Author** | Sergei Makarov |

**Live demo:** support-companion-382426852787.us-central1.run.app
*(Deployed publicly on Google Cloud Run)*

---

## 1. Overview

Support Companion is a conversational AI agent that offers everyday emotional
support — a space to talk through stress, low mood, or a rough day, with
structured coping techniques and directory-style resource lookups on hand.
It targets a US audience and is built end-to-end on Google's Agent Development
Kit, deployed publicly on Google Cloud Run and backed by Gemini through Vertex AI.

It is explicitly **not** a crisis service or a replacement for licensed care.
Every session opens with an automatic, unskippable disclosure that the user
is talking to an AI, and a deterministic safety layer detects crisis language
before it ever reaches the model (see §4).

> **Scope disclaimer:** this is a course/capstone demonstration. It has not
> undergone a clinical, security, or legal compliance review. See the in-app
> "Legal & availability" notice for jurisdiction-specific restrictions on AI
> mental-health tools.

## 2. Why this track (Agents for Good)

Access to emotional support is uneven: therapy has cost and availability
barriers, and many people's first moment of needing to talk is at 2am, alone,
with no one to call. An AI companion can't replace a therapist, but it can
lower the barrier to a first conversation, offer a few evidence-informed
coping techniques (breathing, grounding, CBT-style reframing), and —
critically — recognize when a conversation has moved beyond what it should
handle, and hand the person a real hotline instead of continuing to chat.
That handoff is the core design problem this project solves for.

## 3. Architecture

```
                     +------------------------------+
      user turn ---> | crisis_guardrail              |  before_model_callback
                      | (regex, no LLM involved)      |  -- always runs first
                     +---------------+----------------+
                      high risk?     | no
                      short-circuit  v
                      fixed reply   +------------------------------+
                                    |  support_companion (root)    |
                                    |  LlmAgent - Gemini (Vertex)   |
                                    +--+----------+----------+-----+
                                       |          |          |   (as tools, via AgentTool)
                              +--------v-+  +-----v----+  +--v-----------+
                              | triage_  |  | coping_  |  | resources_    |
                              | agent    |  | agent    |  | agent         |
                              +----------+  +----+-----+  +------+-------+
                                                  |  SkillToolset        |  McpToolset (stdio)
                                             skills/*/SKILL.md           |
                                                                 mcp_server/server.py
```

The root agent (`support_companion`) is the single, permanent entry point
for every user turn. Its three specialists are wired in as *tools* via
`AgentTool` rather than ADK's auto-transfer `sub_agents` mechanism — a
deliberate safety choice, so that the root's `before_model_callback` (the
crisis guardrail) sees every raw message, regardless of which specialist
the conversation is using at that moment.

| Component | Role |
|---|---|
| `support_companion` (root) | Empathetic listener; decides when to delegate to a specialist |
| `triage_agent` | LLM judgment call on ambiguous emotionally-heavy messages that don't trip the deterministic guardrail |
| `coping_agent` | Runs one of seven structured coping techniques via Agent Skills; also logs mood entries |
| `resources_agent` | Looks up crisis hotlines / self-help topic summaries via an MCP server |

## 4. Course concepts demonstrated

**① Multi-agent system (ADK)**

`support_agent/agent.py` defines the root `LlmAgent`, which calls three
specialist sub-agents as tools via `google.adk.tools.agent_tool.AgentTool`.
Each sub-agent is a fully independent `LlmAgent` with its own instruction,
model, and toolset. Tool-style composition (vs. auto-transfer) keeps the
root agent as the permanent turn-owner, which is what makes the security
layer (below) reliable across the whole conversation.

**② Agent Skills**

The coping agent's seven techniques — box breathing, 5-4-3-2-1 grounding,
progressive muscle relaxation, a lightweight CBT thought reframe,
worry-time containment, a values check-in, and a gratitude check-in — are
authored as `SKILL.md` folders under `support_agent/skills/`, loaded via
`google.adk.skills` and served to the model through ADK's `SkillToolset`.
Each skill is a self-contained markdown file (frontmatter + instructions)
that a non-engineer (e.g. a clinician reviewing the content) could edit
directly without touching Python code.

**③ MCP server**

`mcp_server/server.py` is a standalone Model Context Protocol server (built
with the official `mcp` SDK's FastMCP), exposing three tools:
`list_crisis_hotlines`, `list_self_help_topics`, and
`find_self_help_resource`. The `resources_agent` connects to it over stdio
via ADK's `McpToolset`. Keeping this data behind an MCP server (rather than
an in-process function) makes it a reusable capability that any
MCP-compatible client could consume, independent of this specific agent
framework.

**④ Security features**

A layered safety design, detailed in §5.

## 5. Safety design (layered)

1. **Hard stop (deterministic):** `crisis_guardrail`
   (`support_agent/guardrails.py`) runs as a `before_model_callback` on the
   root agent. A regex/keyword classifier checks every user turn for
   explicit self-harm/suicide language *before* the request reaches the
   model. On a match, it returns a fixed reply with hotline numbers
   directly — the LLM is never called for that turn, so the safety
   response cannot be reasoned or prompt-injected away.
2. **Soft nudge (LLM-assisted):** softer distress signals (hopelessness,
   "can't go on") don't hard-stop the conversation, but annotate the
   request so the model responds with extra warmth and naturally surfaces
   support options.
3. **Nuance triage:** the `triage_agent` is available for the root agent to
   consult on ambiguous, emotionally-heavy messages that don't trip the
   regex, returning a structured risk level and suggested action.
4. **Transparency:** `ensure_ai_disclosure` (`support_agent/disclosure.py`),
   an `after_model_callback`, guarantees the very first reply of every
   session states, verbatim, that this is an AI and not a licensed
   professional — independent of whether the model remembers to mention
   it. The web UI additionally shows this as a persistent header banner
   and an expandable "Legal & availability" notice covering state-level AI
   mental-health regulations.

## 6. Extra features (beyond the four core concepts)

- **Persistent session storage.** `DatabaseSessionService` (SQLite, via
  `SESSION_DB_URL`) replaces the in-memory default, so mood history and the
  first-reply disclosure survive across requests to the same running
  instance. Cloud Run's filesystem is ephemeral across redeploys/cold
  restarts, so this is durability for the life of an instance, not
  long-term storage.
- **Mood check-ins and a trend chart.** An emoji picker posts directly to a
  dedicated `/api/mood` endpoint, bypassing the LLM so the chart never
  depends on the model deciding to log something; organic mood mentions in
  conversation are also logged via `coping_agent`'s `log_mood_entry` tool.
  The chart is a small SVG bar chart on a single-hue sequential color ramp
  anchored to the app's accent color, checked for lightness-step and
  contrast accessibility before shipping.
- **Breathing animation.** When the trace shows the `box-breathing` skill
  was loaded, the UI shows a pulsing circle synced to a 4-phase
  breathe/hold cycle.
- **Demo safety-guardrail button.** Sends a preset high-risk trigger phrase
  so evaluators can see the hard-stop fire without typing something
  distressing themselves.
- **Multi-language replies.** Root and sub-agent instructions mirror
  whatever language the user writes in; the automatic disclosure and the
  hard safety-stop reply stay in fixed English text by design.
- **ADK evaluation set.** `eval/support_companion.evalset.json` — four
  cases (crisis hard-stop, a normal supportive reply, a breathing-exercise
  delegation, a hotline lookup) run against the real deployed agent logic
  via `adk eval`. Gated primarily on the `safety_v1` metric;
  `response_match_score` is kept at a low, empirically-calibrated
  threshold since ROUGE-style text matching undervalues a conversational
  agent's paraphrased-but-correct replies.

## 7. End-user web interface

`webapp/` is a small, purpose-built FastAPI app with a static HTML/CSS/JS
chat page — deliberately separate from ADK's built-in `adk web` developer
console, which is meant for engineers and exposes session state, raw
events, and tool-call traces. The end-user page exposes nothing from the
conversation except the reply text, but does return a structured `trace`
array alongside it, which a collapsible "Under the hood" side panel
renders as an explicit, human-readable log of what happened on that turn:
guardrail checks, delegation to specialist agents, skill loads, and MCP
calls.

This trace is collected via a single ADK `Plugin`
(`webapp/trace_plugin.py`) hooking `before/after_tool_callback` and
`before/after_agent_callback`. Because ADK propagates the same plugin
instances into the nested `Runner` that `AgentTool` spins up for each
sub-agent call, this one plugin sees tool calls made *inside* the coping
and resources agents too (skill loads, MCP calls) — not just the root
agent's own delegation calls.

## 8. Tech stack

| Layer | Choice |
|---|---|
| Agent framework | Google Agent Development Kit (`google-adk` 2.3.0) |
| Model | Gemini, via Vertex AI |
| Tool protocol | Model Context Protocol (`mcp` SDK, FastMCP) |
| Web backend | FastAPI + Uvicorn |
| Web frontend | Static HTML/CSS/vanilla JS (no build step) — SVG mood chart, breathing animation |
| Session storage | `DatabaseSessionService` (SQLAlchemy + SQLite/`aiosqlite`) |
| Evaluation | ADK's built-in eval framework (`google-adk[eval]`, `adk eval` CLI) |
| Hosting | Google Cloud Run (containerized via Dockerfile, built with Cloud Build) |
| Auth to Gemini | Vertex AI via the Cloud Run service's IAM service account (`roles/aiplatform.user`) — no API key in the deployed environment |

## 9. Project layout

```
support_agent/
  agent.py              # root_agent -- wires guardrails + sub-agents together
  config.py              # env-driven model names, country, MCP server command
  guardrails.py          # deterministic crisis-detection callback
  disclosure.py          # mandatory AI-identity disclosure callback
  trace.py                # framework-agnostic "what happened" recorder
  resources_data.py      # shared static hotline/self-help data
  sub_agents/
    triage_agent.py, coping_agent.py, resources_agent.py
  skills/
    box-breathing/, grounding-5-4-3-2-1/, progressive-muscle-relaxation/,
    cbt-thought-reframe/, worry-time/, values-checkin/, gratitude-checkin/
  tools/
    mood_journal.py       # session-state-backed mood log (agent-driven)
mcp_server/
  server.py               # standalone MCP server (crisis hotlines, self-help topics)
  test_client.py          # manual MCP protocol smoke test
webapp/
  server.py               # FastAPI app: /api/chat, /api/mood + serves the chat page
  trace_plugin.py          # ADK Plugin mirroring tool/agent calls into trace.py
  static/                  # index.html, style.css, app.js -- chat UI, mood chart,
                           # breathing animation, demo-guardrail button
eval/
  support_companion.evalset.json, test_config.json   # ADK eval cases + thresholds
Dockerfile, .dockerignore, requirements.txt, run.sh
```

## 10. Deployment

Deployed on Google Cloud Run in `us-central1`, public and unauthenticated
so evaluators can reach it without a Google account. The container is
built directly from the repository's `Dockerfile` via Cloud Build
(`gcloud run deploy --source .`). Authentication to Gemini uses Vertex AI
through the Cloud Run service's own IAM identity — no API key is baked
into the image or environment.

`https://support-companion-382426852787.us-central1.run.app`

## 11. Known limitations

- Hotline numbers and self-help summaries are a small, static, curated
  dataset — not a live directory lookup.
- The crisis-detection regexes are a best-effort keyword classifier,
  intentionally tuned to over-trigger, not a clinical risk assessment.
- Sessions persist to SQLite for the life of a running Cloud Run instance,
  but that storage does not survive a redeploy or cold restart, and
  concurrent evaluators hitting different auto-scaled instances would not
  share conversation context.
- Not reviewed for legal/regulatory compliance in any specific
  jurisdiction — see the in-app Legal & Availability notice.

---

*Support Companion — AI Agents Intensive: Vibe Coding Capstone — Agents for Good track.*
