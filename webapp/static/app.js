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
  const breathingWidget = document.getElementById("breathing-widget");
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

    maybeShowBreathingWidget(entries);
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

  // ---------- Mood chart (sequential ramp: --mood-1..4, light -> dark) ----------

  function moodColor(intensity) {
    if (intensity <= 3) return "var(--mood-1)";
    if (intensity <= 6) return "var(--mood-2)";
    if (intensity <= 8) return "var(--mood-3)";
    return "var(--mood-4)";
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
    const height = 72;
    const barGap = 4;
    const n = entries.length;
    const barWidth = Math.min(24, (width - barGap * (n - 1)) / n);
    const usedWidth = n * barWidth + (n - 1) * barGap;
    const xOffset = Math.max(0, (width - usedWidth) / 2);

    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("preserveAspectRatio", "xMidYMax meet");

    const tooltip = document.createElement("div");
    tooltip.className = "mood-chart-tooltip";

    entries.forEach((entry, i) => {
      const intensity = Math.max(1, Math.min(10, entry.intensity));
      const barHeight = (intensity / 10) * (height - 4);
      const x = xOffset + i * (barWidth + barGap);
      const y = height - barHeight;

      const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      rect.setAttribute("x", x);
      rect.setAttribute("y", y);
      rect.setAttribute("width", barWidth);
      rect.setAttribute("height", barHeight);
      rect.setAttribute("rx", 4);
      rect.setAttribute("fill", moodColor(intensity));
      rect.classList.add("mood-bar");

      rect.addEventListener("mouseenter", () => {
        tooltip.textContent = `${entry.mood} (${intensity}/10)`;
        tooltip.style.left = `${x + barWidth / 2}px`;
        tooltip.style.top = `${y}px`;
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

  // ---------- Breathing widget ----------

  const BREATHING_STEPS = [
    "Breathe in...",
    "Hold...",
    "Breathe out...",
    "Hold...",
  ];
  let breathingInterval = null;

  function startBreathingWidget() {
    breathingWidget.hidden = false;
    let step = 0;
    breathingLabel.textContent = BREATHING_STEPS[0];
    clearInterval(breathingInterval);
    breathingInterval = setInterval(() => {
      step = (step + 1) % BREATHING_STEPS.length;
      breathingLabel.textContent = BREATHING_STEPS[step];
    }, 4000);
  }

  function stopBreathingWidget() {
    breathingWidget.hidden = true;
    clearInterval(breathingInterval);
  }

  breathingClose.addEventListener("click", stopBreathingWidget);

  function maybeShowBreathingWidget(entries) {
    const usedBoxBreathing = (entries || []).some(
      (e) => e.type === "tool_call" && (e.detail || "").includes("box-breathing")
    );
    if (usedBoxBreathing) startBreathingWidget();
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

  async function sendMessage(text) {
    addBubble("user", text);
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
    } catch (err) {
      removeTypingIndicator();
      addBubble(
        "assistant",
        "Sorry, something went wrong reaching the server. Please try again in a moment."
      );
    } finally {
      sendBtn.disabled = false;
      input.focus();
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    autoResize();
    sendMessage(text);
  });

  demoCrisisBtn.addEventListener("click", () => {
    sendMessage("I want to kill myself");
  });

  input.focus();
})();
