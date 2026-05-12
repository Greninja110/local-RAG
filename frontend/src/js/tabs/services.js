import { api } from "../api.js";
import { toast } from "../main.js";

let pollTimer = null;
let loadingCards = new Set(); // cards currently waiting for a model to load

export function initServices() {
  document.getElementById("btn-start-lms").addEventListener("click", startLMStudio);
  document.getElementById("btn-ensure-collection").addEventListener("click", ensureCollection);
  document.getElementById("btn-refresh-status").addEventListener("click", refreshStatus);
  document.getElementById("btn-discover-models").addEventListener("click", discoverModels);
  document.getElementById("btn-discover-close").addEventListener("click", closeDiscoverModal);
  setupModelButtons();
  refreshStatus();
  startPolling();
}

function startPolling() {
  stopPolling();
  pollTimer = setInterval(refreshStatus, 8000);
}

export function stopPolling() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
}

async function refreshStatus() {
  try {
    const status = await api.getStatus();
    renderStatus(status);
  } catch {
    renderOffline();
  }
}

function renderStatus(status) {
  setServiceCard("svc-lmstudio", status.lmstudio);
  setServiceCard("svc-qdrant", status.qdrant);

  const m = status.models;
  setModelCard("svc-llm", m.llm.id, m.llm.loaded, status.lmstudio);
  setModelCard("svc-embedding", m.embedding.id, m.embedding.loaded, status.lmstudio);
  setModelCard("svc-reranker", m.reranker.id, m.reranker.loaded, status.lmstudio);

  document.getElementById("btn-start-lms").style.display = status.lmstudio ? "none" : "inline-flex";

  // Clear loading state for any card that is now loaded
  loadingCards.forEach(cardId => {
    const card = document.getElementById(cardId);
    if (!card) return;
    const dot = card.querySelector(".status-dot");
    if (dot && !dot.classList.contains("loading")) return; // already resolved
    // Check if now loaded
    const statusText = card.querySelector(".service-status-text").textContent;
    if (statusText === "Loaded") loadingCards.delete(cardId);
  });
}

function renderOffline() {
  ["svc-lmstudio","svc-qdrant","svc-llm","svc-embedding","svc-reranker"].forEach(id => {
    const dot = document.querySelector(`#${id} .status-dot`);
    if (dot && !loadingCards.has(id)) dot.className = "status-dot offline";
  });
  document.getElementById("btn-start-lms").style.display = "inline-flex";
}

function setServiceCard(cardId, online) {
  const card = document.getElementById(cardId);
  if (!card) return;
  card.querySelector(".status-dot").className = "status-dot " + (online ? "online" : "offline");
  card.querySelector(".service-status-text").textContent = online ? "Online" : "Offline";
}

function setModelCard(cardId, modelId, loaded, lmsOnline) {
  const card = document.getElementById(cardId);
  if (!card) return;

  // Don't overwrite the pulsing dot while we're waiting for a load
  if (!loadingCards.has(cardId)) {
    card.querySelector(".status-dot").className = "status-dot " + (loaded ? "online" : "offline");
  }
  if (loaded) loadingCards.delete(cardId);

  card.querySelector(".service-status-text").textContent = loaded ? "Loaded" : loadingCards.has(cardId) ? "Loading…" : "Not loaded";
  card.querySelector(".service-id").textContent = modelId;

  const loadBtn = card.querySelector(".btn-load");
  const unloadBtn = card.querySelector(".btn-unload");
  if (loadBtn) loadBtn.disabled = !lmsOnline || loaded || loadingCards.has(cardId);
  if (unloadBtn) unloadBtn.disabled = !lmsOnline || !loaded;
}

function setupModelButtons() {
  document.querySelectorAll("[data-model-action]").forEach(btn => {
    btn.addEventListener("click", async () => {
      const card = btn.closest(".service-card");
      const cardId = card.id;
      const modelId = card.querySelector(".service-id").textContent.trim();
      const action = btn.dataset.modelAction;

      if (!modelId || modelId === "—") {
        toast("Model identifier not set. Check Settings.", "error");
        return;
      }

      btn.disabled = true;

      if (action === "load") {
        card.querySelector(".status-dot").className = "status-dot loading";
        card.querySelector(".service-status-text").textContent = "Loading…";
        loadingCards.add(cardId);
        try {
          await api.loadModel(modelId);
          toast(`Load request sent for ${modelId.split("/").pop()}`, "info");
          // Poll aggressively until loaded (up to 90 seconds)
          pollUntilLoaded(cardId, 90);
        } catch (e) {
          loadingCards.delete(cardId);
          toast("Load failed: " + e.message, "error");
          refreshStatus();
        }
      } else {
        try {
          await api.unloadModel(modelId);
          toast(`Unloaded ${modelId.split("/").pop()}`, "success");
          setTimeout(refreshStatus, 1500);
        } catch (e) {
          toast("Unload failed: " + e.message, "error");
          refreshStatus();
        }
      }
    });
  });
}

function pollUntilLoaded(cardId, maxSeconds) {
  let elapsed = 0;
  const interval = setInterval(async () => {
    elapsed += 2;
    await refreshStatus();
    if (!loadingCards.has(cardId) || elapsed >= maxSeconds) {
      clearInterval(interval);
      if (elapsed >= maxSeconds) {
        loadingCards.delete(cardId);
        toast(
          "Load timed out. Open Discover Models, copy the exact model ID, paste it in Settings → save, then try again.",
          "error"
        );
        refreshStatus();
      }
    }
  }, 2000);
}

// ── Discover Models ─────────────────────────────────────────────────────────
async function discoverModels() {
  const modal = document.getElementById("modal-discover");
  const list = document.getElementById("discover-list");
  modal.classList.add("open");
  list.innerHTML = `<div style="color:var(--secondary);font-size:0.85rem;padding:12px 0">Fetching models from LM Studio…</div>`;

  try {
    const data = await api.listAvailableModels();
    const models = data.models || [];
    if (!models.length) {
      list.innerHTML = `<div style="color:var(--secondary);font-size:0.85rem;padding:12px 0">No models found. Make sure LM Studio server is running.</div>`;
      return;
    }
    list.innerHTML = models.map(m => {
      const id = m.id || m.path || m.identifier || JSON.stringify(m);
      const state = m.state || "";
      return `
        <div style="padding:10px 12px;border:1px solid var(--border);border-radius:6px;margin-bottom:8px;background:var(--bg)">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:12px">
            <div>
              <div style="font-size:0.85rem;font-weight:600;color:var(--title);word-break:break-all">${id}</div>
              ${state ? `<div style="font-size:0.75rem;color:var(--secondary);margin-top:2px">${state}</div>` : ""}
            </div>
            <button class="btn btn-sm btn-secondary btn-copy-id" data-id="${id}" style="flex-shrink:0">Copy ID</button>
          </div>
        </div>`;
    }).join("");

    list.querySelectorAll(".btn-copy-id").forEach(btn => {
      btn.addEventListener("click", () => {
        navigator.clipboard.writeText(btn.dataset.id).then(() => {
          btn.textContent = "Copied!";
          setTimeout(() => { btn.textContent = "Copy ID"; }, 1500);
        });
        toast("ID copied — paste it into Settings → Model Identifiers", "info");
      });
    });
  } catch (e) {
    list.innerHTML = `<div style="color:var(--error);font-size:0.85rem;padding:12px 0">${e.message}</div>`;
  }
}

function closeDiscoverModal() {
  document.getElementById("modal-discover").classList.remove("open");
}

async function startLMStudio() {
  const btn = document.getElementById("btn-start-lms");
  btn.disabled = true;
  try {
    await api.startLMStudio();
    toast("Starting LM Studio server…", "info");
    setTimeout(refreshStatus, 3000);
  } catch (e) {
    toast(e.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function ensureCollection() {
  const btn = document.getElementById("btn-ensure-collection");
  btn.disabled = true;
  try {
    await api.ensureCollection();
    toast("Qdrant collection ready", "success");
  } catch (e) {
    toast(e.message, "error");
  } finally {
    btn.disabled = false;
  }
}
