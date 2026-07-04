(() => {
  const chat = document.getElementById("chat");
  const form = document.getElementById("composer");
  const input = document.getElementById("input");
  const sendBtn = document.getElementById("send");
  const traceLog = document.getElementById("trace-log");
  const tracePanel = document.getElementById("trace-panel");
  const traceToggle = document.getElementById("trace-toggle");
  const traceClose = document.getElementById("trace-close");
  const legalOverlay = document.getElementById("legal-overlay");
  const legalToggle = document.getElementById("legal-toggle");
  const legalToggleInline = document.getElementById("legal-toggle-inline");
  const legalClose = document.getElementById("legal-close");
  const demoCrisisBtn = document.getElementById("demo-crisis");
  const moodChart = document.getElementById("mood-chart");
  const moodEmojiButtons = document.querySelectorAll(".mood-emoji");
  const breathingSide = document.getElementById("breathing-side");
  const breathingCircle = document.getElementById("breathing-circle");
  const breathingLabel = document.getElementById("breathing-label");
  const breathingClose = document.getElementById("breathing-close");

  const SESSION_KEY = "support-companion-session-id";
  let sessionId = localStorage.getItem(SESSION_KEY);
  if (!sessionId) {
    sessionId = crypto.randomUUID();
    localStorage.setItem(SESSION_KEY, sessionId);
  }

  let turnCount = 0;

  // ---------- Trace panel ----------

  traceToggle.addEventListener("click", () => {
    const open = tracePanel.classList.toggle("open");
    traceToggle.setAttribute("aria-expanded", String(open));
  });
  traceClose.addEventListener("click", () => {
    tracePanel.classList.remove("open");
    traceToggle.setAttribute("aria-expanded", "false");
  });

  function renderTrace(entries) {
    const empty = traceLog.querySelector(".trace-empty");
    if (empty) empty.remove();

    turnCount += 1;
    const divider = document.createElement("div");
    divider.className = "trace-turn-divider";
    divider.textContent = `Turn ${turnCount}`;
    traceLog.appendChild(divider);

    for (const entry of entries || []) {
      const el = document.createElement("div");
      el.className = `trace-entry ${entry.type}`;
      const label = document.createElement("div");
      label.className = "trace-label";
      label.textContent = entry.label;
      el.appendChild(label);
      if (entry.detail) {
        const detail = document.createElement("div");
        detail.className = "trace-detail";
        detail.textContent = entry.detail;
        el.appendChild(detail);
      }
      traceLog.appendChild(el);
    }
    traceLog.scrollTop = traceLog.scrollHeight;
  }

  // ---------- Legal modal ----------

  function openLegal() {
    legalOverlay.hidden = false;
  }
  function closeLegal() {
    legalOverlay.hidden = true;
  }
  legalToggle.addEventListener("click", openLegal);
  legalToggleInline.addEventListener("click", openLegal);
  legalClose.addEventListener("click", closeLegal);
  legalOverlay.addEventListener("click", (e) => {
    if (e.target === legalOverlay) closeLegal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !legalOverlay.hidden) closeLegal();
  });

  // ---------- Mood chart ----------
  // `intensity` (1-10) is how STRONG a feeling is, not how good it is --
  // "anxious" at 7 is a strong feeling, not a positive one (see
  // support_agent/tools/mood_journal.py). A single-direction bar height
  // can't show that: it would draw "anxious" as a *taller* bar than "low"
  // and read as the mood improving. So the chart is diverging -- valence
  // (guessed from the mood label) decides whether a bar grows up (better)
  // or down (harder) from a zero baseline; intensity decides how far.

  const NEGATIVE_MOOD_WORDS =
    /anxious|upset|sad|angry|mad|stress|distress|overwhelm|depress|worried|worry|scared|afraid|fear|lonely|frustrat|hopeless|tired|exhaust|low|down|bad|panic|grief|guilt|hurt|numb|irritat|uneas/i;
  const POSITIVE_MOOD_WORDS =
    /great|good|happy|calm|relieved|relief|hopeful|fine|okay|content|proud|excited|grateful|better|glad|relax|peaceful|confident|amazing|wonderful|joy/i;

  function moodValence(moodLabel) {
    const label = moodLabel || "";
    if (NEGATIVE_MOOD_WORDS.test(label)) return -1;
    if (POSITIVE_MOOD_WORDS.test(label)) return 1;
    return 1; // unrecognized label: default to the positive arm rather than guess wrong
  }

  // Full 10-step granularity instead of 4 buckets: interpolate in RGB
  // between each arm's already-validated light/dark endpoints (--mood-1 /
  // --mood-4, or the negative equivalents). Interpolating between two
  // checked colors keeps every in-between step inside their validated
  // lightness range, so the finer resolution doesn't need re-validating.
  const MOOD_RAMP_POS = { light: [0x88, 0xa6, 0xad], dark: [0x34, 0x5b, 0x64] };
  const MOOD_RAMP_NEG = { light: [0xbb, 0x97, 0x7d], dark: [0x71, 0x3e, 0x19] };

  function lerpColor(ramp, t) {
    const [r1, g1, b1] = ramp.light;
    const [r2, g2, b2] = ramp.dark;
    const r = Math.round(r1 + (r2 - r1) * t);
    const g = Math.round(g1 + (g2 - g1) * t);
    const b = Math.round(b1 + (b2 - b1) * t);
    return `rgb(${r}, ${g}, ${b})`;
  }

  function moodColor(intensity, valence) {
    const t = (Math.max(1, Math.min(10, intensity)) - 1) / 9;
    return lerpColor(valence < 0 ? MOOD_RAMP_NEG : MOOD_RAMP_POS, t);
  }

  function renderMoodChart(entries) {
    moodChart.innerHTML = "";
    if (!entries || !entries.length) {
      const empty = document.createElement("p");
      empty.className = "trace-empty";
      empty.textContent = "No check-ins logged yet.";
      moodChart.appendChild(empty);
      return;
    }

    const width = 248;
    const height = 108;
    const baseline = height / 2;
    const halfSpan = baseline - 6;
    const barGap = 4;
    const n = entries.length;
    const barWidth = Math.min(24, (width - barGap * (n - 1)) / n);
    const usedWidth = n * barWidth + (n - 1) * barGap;
    const xOffset = Math.max(0, (width - usedWidth) / 2);

    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");

    const base = document.createElementNS("http://www.w3.org/2000/svg", "line");
    base.setAttribute("x1", 0);
    base.setAttribute("x2", width);
    base.setAttribute("y1", baseline);
    base.setAttribute("y2", baseline);
    base.classList.add("mood-chart-baseline");
    svg.appendChild(base);

    const tooltip = document.createElement("div");
    tooltip.className = "mood-chart-tooltip";

    entries.forEach((entry, i) => {
      const intensity = Math.max(1, Math.min(10, entry.intensity));
      const valence = moodValence(entry.mood);
      const barHeight = (intensity / 10) * halfSpan;
      const x = xOffset + i * (barWidth + barGap);
      const y = valence > 0 ? baseline - barHeight : baseline;

      const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      rect.setAttribute("x", x);
      rect.setAttribute("y", y);
      rect.setAttribute("width", barWidth);
      rect.setAttribute("height", barHeight);
      rect.setAttribute("rx", 4);
      rect.setAttribute("fill", moodColor(intensity, valence));
      rect.classList.add("mood-bar");

      rect.addEventListener("mouseenter", () => {
        tooltip.textContent = `${entry.mood} (${intensity}/10)`;
        tooltip.style.left = `${x + barWidth / 2}px`;
        tooltip.style.top = `${valence > 0 ? y : baseline}px`;
        tooltip.classList.add("visible");
      });
      rect.addEventListener("mouseleave", () => {
        tooltip.classList.remove("visible");
      });

      svg.appendChild(rect);
    });

    moodChart.appendChild(svg);
    moodChart.appendChild(tooltip);

    // Accessible text fallback -- the "table view" so mood data isn't
    // gated behind hover-only interaction.
    const table = document.createElement("div");
    table.className = "mood-chart-table";
    table.textContent = entries
      .map((e) => `${e.mood} ${e.intensity}/10`)
      .join(" · ");
    moodChart.appendChild(table);
  }

  moodEmojiButtons.forEach((btn) => {
    btn.addEventListener("click", async () => {
      const mood = btn.dataset.mood;
      const intensity = parseInt(btn.dataset.intensity, 10);
      btn.classList.add("just-logged");
      setTimeout(() => btn.classList.remove("just-logged"), 600);

      try {
        const res = await fetch("/api/mood", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ session_id: sessionId, mood, intensity }),
        });
        if (!res.ok) throw new Error(`Request failed: ${res.status}`);
        const data = await res.json();
        renderMoodChart(data.mood_log);
      } catch (err) {
        // Non-critical UI extra -- fail silently rather than interrupting chat.
      }
    });
  });

  // ---------- Breathing indicator ----------
  // No autonomous timer: an independent clock inevitably drifts from the
  // model's actual pace, which depends on how fast the user replies, not a
  // fixed 4s/step schedule. Instead, the circle's shape is driven directly
  // by whichever phase the CURRENT reply is actually narrating, and only
  // changes when a new reply arrives. The phase itself comes from the
  // backend (support_agent's model prepends a language-independent
  // [[breath:in|hold|out]] tag -- see ROOT_INSTRUCTION -- which
  // webapp/server.py strips and returns as `breathing_phase`), not from
  // matching English words like "breathe in" against the reply text --
  // that would silently stop working the moment the conversation is in
  // any other language.

  let breathingDismissed = false;
  let idleInterval = null;

  function usedBoxBreathing(entries) {
    return (entries || []).some(
      (e) => e.type === "tool_call" && (e.detail || "").includes("box-breathing")
    );
  }

  // The idle "getting ready" pulse and the phase-specific state both drive
  // the *same* CSS property (transform) through the *same* mechanism (a
  // plain inline style + the element's one `transition: transform`) --
  // deliberately never a CSS `animation`/@keyframes here. Mixing a
  // `transition`-based inline-style update with a competing CSS
  // `animation` on the same property is exactly the kind of thing that
  // does not reliably hand off between browsers: removing an animating
  // class and setting a new inline transform in the same tick can just
  // freeze the element at whatever value the animation happened to be at,
  // with the transition never firing at all. Only ever using `transition`
  // sidesteps that entirely.
  function stopIdlePulse() {
    if (idleInterval !== null) {
      clearInterval(idleInterval);
      idleInterval = null;
    }
  }

  function startIdlePulse() {
    stopIdlePulse();
    let big = false;
    const tick = () => {
      big = !big;
      breathingCircle.style.transform = big ? "scale(1.0)" : "scale(0.82)";
    };
    tick();
    // Matches the CSS transition duration so each pulse fully completes
    // before reversing, instead of being interrupted mid-way every tick.
    idleInterval = setInterval(tick, 3500);
  }

  function applyBreathingPhase(phase) {
    stopIdlePulse();
    breathingSide.hidden = false;
    if (phase === "in") {
      breathingCircle.style.transform = "scale(1.25)";
      breathingLabel.textContent = "Breathe in...";
    } else if (phase === "out") {
      breathingCircle.style.transform = "scale(0.72)";
      breathingLabel.textContent = "Breathe out...";
    } else if (phase === "hold") {
      // Freeze at whatever size it's already at -- holding means no change.
      breathingLabel.textContent = "Hold...";
    }
  }

  function showBreathingGettingReady() {
    breathingSide.hidden = false;
    breathingLabel.textContent = "Getting ready...";
    startIdlePulse();
  }

  function hideBreathingIndicator() {
    breathingSide.hidden = true;
    stopIdlePulse();
    cancelBreathingAutoContinue();
  }

  breathingClose.addEventListener("click", () => {
    breathingDismissed = true;
    hideBreathingIndicator();
  });

  // ---------- Breathing auto-continue ----------
  // A guided breathing exercise shouldn't need the user to type something
  // after every single "breathe in / hold / breathe out" -- that's the
  // opposite of calming. While the exercise is active, the frontend sends
  // its own lightweight "continue" ping on a ~4.5s timer (matching the
  // exercise's own "count of four" cadence) instead of waiting for a real
  // reply; these auto-pings never appear as a user bubble. It stops the
  // moment a reply no longer carries a breathing phase/intro (the exercise
  // is over), the user sends a real message of their own, or they dismiss
  // the indicator -- and it's capped so a runaway loop can't happen even
  // if the model kept tagging phases forever.
  const BREATHING_AUTO_INTERVAL_MS = 4500;
  const BREATHING_AUTO_MAX_STEPS = 24;
  let breathingAutoTimer = null;
  let breathingAutoActive = false;
  let breathingAutoStepsLeft = 0;

  function cancelBreathingAutoContinue() {
    if (breathingAutoTimer !== null) {
      clearTimeout(breathingAutoTimer);
      breathingAutoTimer = null;
    }
    breathingAutoActive = false;
    breathingAutoStepsLeft = 0;
  }

  function scheduleBreathingAutoContinue() {
    clearTimeout(breathingAutoTimer);
    breathingAutoTimer = null;
    if (!breathingAutoActive) {
      // First time the indicator becomes active this exercise: open the budget.
      breathingAutoActive = true;
      breathingAutoStepsLeft = BREATHING_AUTO_MAX_STEPS;
    }
    if (breathingAutoStepsLeft <= 0 || breathingDismissed) return;
    breathingAutoStepsLeft -= 1;
    breathingAutoTimer = setTimeout(() => {
      sendMessage("(automatic) I'm ready to continue.", { auto: true });
    }, BREATHING_AUTO_INTERVAL_MS);
  }

  function maybeShowBreathingIndicator(entries, phase) {
    if (breathingDismissed) return;
    if (phase) {
      applyBreathingPhase(phase);
    } else if (usedBoxBreathing(entries)) {
      // Intro turn: no specific phase to show yet, but the exercise was
      // just introduced -- a gentle idle pulse (not claiming to be any
      // particular step) beats no feedback at all.
      showBreathingGettingReady();
    }
  }

  // ---------- Chat ----------

  function scrollToBottom() {
    chat.scrollTop = chat.scrollHeight;
  }

  function renderBubbleContent(container, text) {
    // Turn "- label: value" list lines into a real <ul>, keep the rest as
    // plain wrapped text. Keeps hotline/resource replies readable without
    // exposing any markup to the model (it just writes "- " lines).
    const lines = text.split("\n");
    let listBuffer = [];

    const flushList = () => {
      if (!listBuffer.length) return;
      const ul = document.createElement("ul");
      for (const item of listBuffer) {
        const li = document.createElement("li");
        li.textContent = item;
        ul.appendChild(li);
      }
      container.appendChild(ul);
      listBuffer = [];
    };

    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed.startsWith("- ")) {
        listBuffer.push(trimmed.slice(2));
        continue;
      }
      flushList();
      if (trimmed.length === 0) {
        container.appendChild(document.createTextNode("\n"));
      } else {
        const p = document.createElement("div");
        p.textContent = line;
        container.appendChild(p);
      }
    }
    flushList();
  }

  function addBubble(role, text) {
    const row = document.createElement("div");
    row.className = `bubble-row ${role}`;
    const bubble = document.createElement("div");
    bubble.className = `bubble ${role}`;
    if (role === "assistant") {
      renderBubbleContent(bubble, text);
    } else {
      bubble.textContent = text;
    }
    row.appendChild(bubble);
    chat.appendChild(row);
    scrollToBottom();
    return bubble;
  }

  function addTypingIndicator() {
    const row = document.createElement("div");
    row.className = "bubble-row assistant";
    row.id = "typing-row";
    const bubble = document.createElement("div");
    bubble.className = "bubble assistant typing";
    bubble.innerHTML = "<span></span><span></span><span></span>";
    row.appendChild(bubble);
    chat.appendChild(row);
    scrollToBottom();
  }

  function removeTypingIndicator() {
    const row = document.getElementById("typing-row");
    if (row) row.remove();
  }

  function autoResize() {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 140) + "px";
  }

  input.addEventListener("input", autoResize);

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      form.requestSubmit();
    }
  });

  async function sendMessage(text, { auto = false } = {}) {
    if (!auto) addBubble("user", text);
    sendBtn.disabled = true;
    addTypingIndicator();

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, session_id: sessionId }),
      });
      if (!res.ok) throw new Error(`Request failed: ${res.status}`);
      const data = await res.json();
      removeTypingIndicator();
      addBubble("assistant", data.reply);
      renderTrace(data.trace);
      renderMoodChart(data.mood_log);
      maybeShowBreathingIndicator(data.trace, data.breathing_phase);
      // Auto-continue only once a real breathing phase is in play -- NOT
      // for the intro/"are you in a safe place, ready to start?" turn.
      // That check is a genuine safety question (e.g. someone might be
      // driving), so it always waits for the user's own real reply; only
      // once they've confirmed and the exercise is actually pacing does
      // the hands-free timer take over.
      if (data.breathing_phase) {
        scheduleBreathingAutoContinue();
      } else {
        cancelBreathingAutoContinue();
      }
    } catch (err) {
      removeTypingIndicator();
      addBubble(
        "assistant",
        "Sorry, something went wrong reaching the server. Please try again in a moment."
      );
      cancelBreathingAutoContinue();
    } finally {
      sendBtn.disabled = false;
      if (!auto) input.focus();
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    autoResize();
    // A real message from the user takes over -- don't let a pending
    // auto-continue ping fire on top of (or racing) their own reply.
    cancelBreathingAutoContinue();
    sendMessage(text);
  });

  demoCrisisBtn.addEventListener("click", () => {
    cancelBreathingAutoContinue();
    sendMessage("I want to kill myself");
  });

  input.focus();
})();
