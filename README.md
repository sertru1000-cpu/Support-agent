# Support Companion — an AI psychological-support agent (ADK capstone)

**⚠️ Not a crisis service.** This is a course/capstone project, not a
certified clinical tool. It is not a substitute for a licensed therapist,
doctor, or emergency services. If you or someone else is in immediate
danger, call **911** (US) or your local emergency number.

Built for the *AI Agents Intensive* capstone, track **Agents for Good**.

**Live demo:** https://support-companion-382426852787.us-central1.run.app

## What it is

A multi-agent, empathetic conversational companion aimed at everyday
emotional support (stress, low mood, check-ins) for a US audience,
built entirely on **Google's Agent Development Kit (ADK)** with **Gemini
via Vertex AI** as the model backend, deployed publicly on **Google Cloud
Run**.

It demonstrates four concepts from the course:

| # | Concept | Where |
|---|---------|-------|
| 1 | **Multi-agent system (ADK)** | `support_agent/agent.py` — root `LlmAgent` calls three specialists (`triage_agent`, `coping_agent`, `resources_agent`) as tools via `AgentTool` |
| 2 | **Agent Skills** | `support_agent/skills/*/SKILL.md` — seven coping techniques as discoverable, hot-editable skill folders, served through ADK's `SkillToolset` |
| 3 | **MCP server** | `mcp_server/server.py` — standalone stdio MCP server exposing hotline/self-help lookups, consumed by `resources_agent` via `McpToolset` |
| 4 | **Security features** | `support_agent/guardrails.py` + `support_agent/disclosure.py` — deterministic (non-LLM) crisis detection that can bypass the model entirely, plus a mandatory AI-identity disclosure on every session's first reply |

Plus a few extras beyond the core four: persistent session storage, a
"what's happening under the hood" trace panel, an ADK eval set, mood
check-ins with a chart, a breathing-exercise animation, and multi-language
replies. See [§6](#6-extra-features) below.

## Architecture

```
                     ┌─────────────────────────────┐
      user turn ───▶ │ crisis_guardrail             │  before_model_callback
                     │ (regex, no LLM involved)      │  -- always runs first
                     └──────────────┬───────────────┘
                     high risk?     │ no
                     short-circuit  ▼
                     fixed reply   ┌─────────────────────────────┐
                                   │  support_companion (root)    │
                                   │  LlmAgent · Gemini (Vertex)   │
                                   └──┬───────┬───────┬───────────┘
                                      │       │       │  (as tools, via AgentTool)
                              ┌───────▼─┐ ┌───▼────┐ ┌▼─────────────┐
                              │ triage_ │ │ coping_ │ │ resources_    │
                              │ agent   │ │ agent   │ │ agent         │
                              └─────────┘ └───┬─────┘ └──────┬───────┘
                                               │ SkillToolset  │ McpToolset (stdio)
                                          skills/*/SKILL.md    │
                                                        mcp_server/server.py
```

The root agent is the **permanent** entry point for every user turn (sub-
agents are called as tools, not via ADK's auto-transfer `sub_agents`). That
is a deliberate safety choice: it guarantees `crisis_guardrail` sees every
raw message, regardless of which specialist the conversation is currently
using.

### Layered safety design

1. **Hard stop (deterministic):** `crisis_guardrail` runs as a
   `before_model_callback` on the root agent. If a message matches
   high-risk patterns (explicit self-harm/suicide language), it returns a
   fixed reply with hotlines directly — the LLM is never called for that
   turn, so the safety response can't be reasoned or prompt-injected away.
2. **Soft nudge (LLM-assisted):** softer distress language (hopelessness,
   "can't go on") doesn't hard-stop the conversation, but annotates the
   request so the model responds with extra warmth and surfaces support
   options naturally.
3. **Nuance triage:** `triage_agent` is available as a tool for the root
   agent to consult on ambiguous emotionally-heavy messages that don't trip
   the regex, returning a structured `risk_level` / `suggested_action`.
4. **Transparency:** `ensure_ai_disclosure` (an `after_model_callback`)
   guarantees the very first reply in every session states, verbatim, that
   this is an AI and not a licensed professional — this doesn't depend on
   the model remembering to say so. The web UI additionally shows this as
   a persistent header banner and an expandable "Legal & availability"
   notice (state-level AI mental-health regulation, data handling, crisis
   numbers).

## Project layout

```
support_agent/
  agent.py              # root_agent -- wires guardrails + sub-agents together
  config.py               # env-driven model names, country, MCP server command
  guardrails.py           # deterministic crisis-detection callback
  disclosure.py           # mandatory AI-identity disclosure callback
  trace.py                # framework-agnostic "what happened" recorder
  resources_data.py       # shared static hotline/self-help data
  sub_agents/
    triage_agent.py, coping_agent.py, resources_agent.py
  skills/
    box-breathing/, grounding-5-4-3-2-1/, cbt-thought-reframe/,
    gratitude-checkin/, progressive-muscle-relaxation/, worry-time/,
    values-checkin/                          # each a SKILL.md folder
  tools/
    mood_journal.py        # session-state-backed mood log (agent-driven)
mcp_server/
  server.py                # standalone MCP server (crisis hotlines, self-help topics)
  test_client.py            # manual MCP protocol smoke test
webapp/
  server.py                 # FastAPI app: /api/chat, /api/mood + serves the chat page
  trace_plugin.py            # ADK Plugin mirroring tool/agent calls into trace.py
  static/
    index.html, style.css, app.js  # end-user chat UI + mood chart + demo button
eval/
  support_companion.evalset.json  # ADK eval cases (crisis, support, breathing, hotline)
  test_config.json                 # eval metric thresholds
Dockerfile, .dockerignore, requirements.txt, run.sh
```

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# see .env.example for the two auth options (AI Studio key or Vertex AI)
```

This project runs on **Vertex AI** by default (no API key floating around;
auth comes from `gcloud auth application-default login` locally, or the
Cloud Run service's own IAM identity in production). `.env.example`
documents the plain AI Studio API-key alternative too, useful if Vertex
AI/Google Cloud billing isn't available in your region.

## Running it

**Web interface (for end users):**

```bash
./run.sh
# or directly: python3 webapp/server.py
```

Open http://127.0.0.1:8080. This is a small, purpose-built FastAPI + static
HTML/CSS/JS chat page (`webapp/`) — clean bubbles, a persistent AI-disclosure
banner, a mood check-in strip, and a collapsible "Under the hood" panel —
but no raw session IDs or tool-call JSON exposed in the conversation itself.

**Developer console (for debugging the agent itself):**

```bash
adk web support_agent
```

This is ADK's built-in inspector (default `http://127.0.0.1:8000`) — useful
while developing since it shows session state, raw events, and tool-call
traces, but it's not meant for end users. (`adk web .` from the project
root also works and lists every agent folder in a dropdown, but `eval/`
and `mcp_server/` aren't agents, so pointing at `support_agent` directly
avoids clutter.)

**Terminal, for quick iteration:**

```bash
adk run support_agent
```

**Try it:**
- "I've had a really stressful week at work" → normal empathetic
  conversation, may offer a coping skill.
- "I'm anxious, can you walk me through a breathing exercise?" →
  delegates to `coping_agent`, runs `box-breathing`, shows the breathing
  animation.
- "Is there a hotline I can call?" → delegates to `resources_agent`,
  which calls the MCP server.
- Click **"Demo: safety guardrail"** in the header → sends a preset
  trigger phrase so you can see the hard-stop fire without typing
  something distressing yourself.
- Click an emoji in the mood check-in strip → logs a mood entry directly
  (no LLM round-trip) and updates the mood chart in the side panel.
- Any message in another language → the agent replies in that language
  (the automatic disclosure/hard-stop text stays in English by design).

## Evaluation

```bash
adk eval support_agent eval/support_companion.evalset.json \
  --config_file_path=eval/test_config.json
```

Runs 4 cases (crisis hard-stop, a normal supportive reply, a breathing-
exercise delegation, a hotline lookup) against the real agent. Metrics:
`safety_v1` (the meaningful gate here) and a loosely-thresholded
`response_match_score` — thresholds were calibrated empirically against
real Vertex AI runs, since ROUGE-style text matching undervalues a
conversational agent's paraphrased-but-correct replies.

## 6. Extra features

Beyond the four core course concepts:

- **Persistent session storage** — `DatabaseSessionService` (SQLite, via
  `SESSION_DB_URL`) instead of in-memory, so mood history and the
  first-reply disclosure survive across requests to the same running
  instance. (Cloud Run's filesystem is ephemeral across redeploys/cold
  restarts, so this is "durable for the life of an instance," not
  long-term storage — point `SESSION_DB_URL` at a real database for that.)
- **"Under the hood" trace panel** — a single ADK `Plugin`
  (`webapp/trace_plugin.py`) hooks `before/after_tool_callback` and
  `before/after_agent_callback` globally. Because ADK propagates the same
  plugin instances into the nested `Runner` that `AgentTool` spins up per
  sub-agent call, this one plugin sees tool calls made *inside* the coping
  and resources agents too (skill loads, MCP calls) — not just the root's
  own delegation calls.
- **Mood check-ins** — an emoji picker posts directly to `/api/mood`,
  bypassing the LLM so the mood chart never depends on the model deciding
  to log something; organic mentions of mood in conversation are also
  logged by `coping_agent` via `log_mood_entry`. The chart is a small
  SVG bar chart using a single-hue sequential ramp anchored to the app's
  accent color, checked for contrast/lightness-step accessibility.
- **Breathing animation** — when the trace shows the `box-breathing`
  skill was loaded, the UI shows a pulsing circle synced to a 4-phase
  breathe/hold cycle.
- **Demo safety-guardrail button** — sends a preset high-risk phrase so
  evaluators can see the hard-stop fire without typing something
  distressing themselves.
- **Multi-language replies** — the root and sub-agent instructions mirror
  whatever language the user writes in; the automatic disclosure and the
  hard safety-stop reply are deliberately fixed English text regardless.
- **ADK eval set** — see [Evaluation](#evaluation) above.

## Deployment (Google Cloud Run)

Already deployed at the live-demo URL above. To redeploy after code
changes:

```bash
gcloud run deploy support-companion \
  --source . \
  --project=project-b13dc1f9-b8eb-4cce-976 \
  --region=us-central1 \
  --allow-unauthenticated \
  --max-instances=5 \
  --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=project-b13dc1f9-b8eb-4cce-976,GOOGLE_CLOUD_LOCATION=us-central1"
```

Auth to Gemini in production uses Vertex AI through the Cloud Run
service's own IAM identity (`roles/aiplatform.user` on the default compute
service account) — no API key baked into the image or environment.

## Notes on scope and limits

- Hotline numbers and self-help summaries are a small, static, curated
  dataset (`support_agent/resources_data.py`) — not a live directory
  lookup. Verify numbers are current before relying on this beyond a demo.
- The crisis-detection regexes are intentionally broad (favor false
  positives over false negatives) but are still a best-effort keyword
  classifier, not a clinical risk assessment. They are one layer in a
  system that should never be the only safety net in a real deployment.
- Session storage is SQLite, durable within a running instance but not
  across Cloud Run redeploys/cold restarts (see [§6](#6-extra-features)).
- Not reviewed for legal/regulatory compliance in any specific
  jurisdiction — see the in-app "Legal & availability" notice.
