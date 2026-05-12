import { api } from "./api.js";
import { initDocuments, loadDocuments } from "./tabs/documents.js";
import { initServices, stopPolling } from "./tabs/services.js";
import { initSettings } from "./tabs/settings.js";

// ── Theme ──────────────────────────────────────────────────────────────────
export function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
}

// ── Toast ──────────────────────────────────────────────────────────────────
let toastTimer = null;
export function toast(msg, type = "info") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `show ${type}`;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.className = ""; }, 3500);
}

// ── Sidebar ────────────────────────────────────────────────────────────────
function initSidebar() {
  const sidebar = document.getElementById("sidebar");
  document.getElementById("hamburger").addEventListener("click", () => {
    sidebar.classList.toggle("collapsed");
  });
  document.querySelectorAll(".nav-item").forEach(item => {
    item.addEventListener("click", () => switchTab(item.dataset.tab));
  });
}

function switchTab(tabId) {
  document.querySelectorAll(".nav-item").forEach(el => {
    el.classList.toggle("active", el.dataset.tab === tabId);
  });
  document.querySelectorAll(".tab-panel").forEach(el => {
    el.classList.toggle("active", el.id === `tab-${tabId}`);
  });
  if (tabId !== "services") stopPolling();
  if (tabId === "services") initServices();
}

// ── Sessions ───────────────────────────────────────────────────────────────
let currentSessionId = null;
let isStreaming = false;

async function loadSessions() {
  const sessions = await api.listSessions();
  const sel = document.getElementById("session-select");
  sel.innerHTML = `<option value="">New session</option>` +
    sessions.map(s =>
      `<option value="${s.id}">${formatSessionLabel(s)}</option>`
    ).join("");
  if (currentSessionId) sel.value = currentSessionId;
}

function formatSessionLabel(s) {
  const d = new Date(s.created_at);
  const date = d.toLocaleDateString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  return `${date} — ${s.preview.slice(0, 40)}${s.preview.length > 40 ? "…" : ""}`;
}

async function switchSession(id) {
  clearMessages();
  if (!id) {
    currentSessionId = null;
    return;
  }
  currentSessionId = id;
  try {
    const session = await api.getSession(id);
    renderSessionHistory(session.messages);
  } catch (e) {
    toast(e.message, "error");
  }
}

function renderSessionHistory(messages) {
  const container = document.getElementById("messages");
  container.innerHTML = "";
  for (const msg of messages) {
    appendMessage(msg.role, msg.content, msg.sources || []);
  }
  scrollToBottom();
}

// ── Chat ───────────────────────────────────────────────────────────────────
function clearMessages() {
  const container = document.getElementById("messages");
  container.innerHTML = `
    <div class="empty-state" id="empty-state">
      <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
      </svg>
      <span>Ask a question about your documents</span>
    </div>`;
}

function scrollToBottom() {
  const c = document.getElementById("messages");
  c.scrollTop = c.scrollHeight;
}

function appendMessage(role, content, sources = []) {
  const empty = document.getElementById("empty-state");
  if (empty) empty.remove();

  const div = document.createElement("div");
  div.className = `msg ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";
  bubble.textContent = content;
  div.appendChild(bubble);

  if (role === "assistant" && sources.length) {
    const toggle = document.createElement("button");
    toggle.className = "sources-toggle";
    toggle.innerHTML = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg> ${sources.length} source${sources.length > 1 ? "s" : ""}`;

    const list = document.createElement("div");
    list.className = "sources-list";
    sources.forEach(s => {
      const card = document.createElement("div");
      card.className = "source-card";
      card.innerHTML = `<div class="source-header"><span>${s.doc_name}</span><span class="source-score">score: ${s.score.toFixed(3)}</span></div><div>${s.text.slice(0, 180)}${s.text.length > 180 ? "…" : ""}</div>`;
      list.appendChild(card);
    });

    toggle.addEventListener("click", () => {
      list.classList.toggle("open");
      toggle.querySelector("svg").style.transform = list.classList.contains("open") ? "rotate(180deg)" : "";
    });

    div.appendChild(toggle);
    div.appendChild(list);
  }

  document.getElementById("messages").appendChild(div);
  scrollToBottom();
  return bubble;
}

function showTypingIndicator() {
  const empty = document.getElementById("empty-state");
  if (empty) empty.remove();
  const div = document.createElement("div");
  div.className = "msg assistant";
  div.id = "typing-indicator";
  div.innerHTML = `<div class="typing-indicator"><div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div></div>`;
  document.getElementById("messages").appendChild(div);
  scrollToBottom();
}

function removeTypingIndicator() {
  document.getElementById("typing-indicator")?.remove();
}

async function sendMessage() {
  if (isStreaming) return;
  const textarea = document.getElementById("chat-input");
  const query = textarea.value.trim();
  if (!query) return;

  isStreaming = true;
  textarea.value = "";
  textarea.style.height = "46px";
  document.getElementById("btn-send").disabled = true;

  if (!currentSessionId) {
    try {
      const session = await api.createSession();
      currentSessionId = session.id;
      await loadSessions();
      document.getElementById("session-select").value = currentSessionId;
    } catch (e) {
      toast("Failed to create session: " + e.message, "error");
      isStreaming = false;
      document.getElementById("btn-send").disabled = false;
      return;
    }
  }

  appendMessage("user", query);
  showTypingIndicator();

  const docFilter = document.getElementById("scope-select").value || null;

  try {
    const response = await api.streamChat(query, currentSessionId, docFilter);
    if (!response.ok) {
      throw new Error("Stream request failed");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let sources = [];
    let assistantBubble = null;
    let fullContent = "";

    removeTypingIndicator();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const lines = buffer.split("\n");
      buffer = lines.pop();

      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        const raw = line.slice(6).trim();
        if (!raw) continue;
        try {
          const event = JSON.parse(raw);
          if (event.type === "sources") {
            sources = event.sources;
          } else if (event.type === "token") {
            if (!assistantBubble) {
              const div = document.createElement("div");
              div.className = "msg assistant";
              assistantBubble = document.createElement("div");
              assistantBubble.className = "msg-bubble";
              div.appendChild(assistantBubble);
              document.getElementById("messages").appendChild(div);
            }
            fullContent += event.content;
            assistantBubble.textContent = fullContent;
            scrollToBottom();
          } else if (event.type === "done") {
            if (assistantBubble && sources.length) {
              const wrapper = assistantBubble.parentElement;
              const toggle = document.createElement("button");
              toggle.className = "sources-toggle";
              toggle.innerHTML = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg> ${sources.length} source${sources.length > 1 ? "s" : ""}`;
              const list = document.createElement("div");
              list.className = "sources-list";
              sources.forEach(s => {
                const card = document.createElement("div");
                card.className = "source-card";
                card.innerHTML = `<div class="source-header"><span>${s.doc_name}</span><span class="source-score">score: ${s.score.toFixed(3)}</span></div><div>${s.text.slice(0, 180)}${s.text.length > 180 ? "…" : ""}</div>`;
                list.appendChild(card);
              });
              toggle.addEventListener("click", () => {
                list.classList.toggle("open");
                toggle.querySelector("svg").style.transform = list.classList.contains("open") ? "rotate(180deg)" : "";
              });
              wrapper.appendChild(toggle);
              wrapper.appendChild(list);
            }
            await loadSessions();
          } else if (event.type === "error") {
            removeTypingIndicator();
            toast(event.message, "error");
          }
        } catch {}
      }
    }
  } catch (e) {
    removeTypingIndicator();
    toast(e.message, "error");
  } finally {
    isStreaming = false;
    document.getElementById("btn-send").disabled = false;
    textarea.focus();
  }
}

// ── Boot ───────────────────────────────────────────────────────────────────
async function boot() {
  try {
    const settings = await api.getSettings();
    applyTheme(settings.theme);
  } catch {
    applyTheme("dark");
  }

  initSidebar();
  switchTab("home");

  initDocuments(docId => {
    const sel = document.getElementById("scope-select");
    if (docId) sel.value = docId;
    else sel.value = "";
  });

  clearMessages();
  await loadSessions();

  document.getElementById("session-select").addEventListener("change", e => {
    switchSession(e.target.value);
  });

  document.getElementById("btn-new-session").addEventListener("click", async () => {
    currentSessionId = null;
    document.getElementById("session-select").value = "";
    clearMessages();
  });

  const textarea = document.getElementById("chat-input");
  textarea.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });
  textarea.addEventListener("input", () => {
    textarea.style.height = "46px";
    textarea.style.height = Math.min(textarea.scrollHeight, 140) + "px";
  });

  document.getElementById("btn-send").addEventListener("click", sendMessage);

  document.querySelectorAll(".nav-item").forEach(item => {
    if (item.dataset.tab === "settings") {
      item.addEventListener("click", () => initSettings(), { once: false });
    }
  });
}

document.addEventListener("DOMContentLoaded", boot);
