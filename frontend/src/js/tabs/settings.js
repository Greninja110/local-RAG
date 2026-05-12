import { api } from "../api.js";
import { toast, applyTheme } from "../main.js";

let themeListenerAdded = false;

export function initSettings() {
  loadAndRender();
  document.getElementById("btn-save-settings").addEventListener("click", saveSettings);
  document.getElementById("temp-slider").addEventListener("input", e => {
    document.getElementById("temp-val").textContent = parseFloat(e.target.value).toFixed(2);
  });
}

async function loadAndRender() {
  try {
    const [s, pathInfo] = await Promise.all([
      api.getSettings(),
      api.getDataPath().catch(() => null),
    ]);

    document.getElementById("s-lms-url").value       = s.lmstudio_url;
    document.getElementById("s-qdrant-url").value    = s.qdrant_url;
    document.getElementById("s-collection").value    = s.qdrant_collection;
    document.getElementById("s-llm-model").value     = s.llm_model;
    document.getElementById("s-embed-model").value   = s.embedding_model;
    document.getElementById("s-rerank-model").value  = s.reranker_model;
    document.getElementById("s-embed-dims").value    = s.embedding_dimensions;
    document.getElementById("s-chunk-size").value    = s.chunk_size;
    document.getElementById("s-chunk-overlap").value = s.chunk_overlap;
    document.getElementById("s-top-n").value         = s.top_n_reranker;
    document.getElementById("s-top-k").value         = s.top_k_no_reranker;
    document.getElementById("s-reranker-toggle").checked = s.reranker_enabled;
    document.getElementById("temp-slider").value     = s.temperature;
    document.getElementById("temp-val").textContent  = s.temperature.toFixed(2);
    document.getElementById("s-max-tokens").value    = s.max_tokens;
    document.getElementById("s-system-prompt").value = s.system_prompt;
    document.getElementById("s-theme").checked       = s.theme === "dark";

    if (pathInfo) {
      document.getElementById("s-data-path").textContent = pathInfo.data_dir;
    }

    if (!themeListenerAdded) {
      document.getElementById("s-theme").addEventListener("change", e => {
        applyTheme(e.target.checked ? "dark" : "light");
      });
      themeListenerAdded = true;
    }
  } catch (e) {
    toast("Failed to load settings: " + e.message, "error");
  }
}

async function saveSettings() {
  const btn = document.getElementById("btn-save-settings");
  btn.disabled = true;
  try {
    const s = {
      lmstudio_url:       document.getElementById("s-lms-url").value.trim(),
      qdrant_url:         document.getElementById("s-qdrant-url").value.trim(),
      qdrant_collection:  document.getElementById("s-collection").value.trim(),
      llm_model:          document.getElementById("s-llm-model").value.trim(),
      embedding_model:    document.getElementById("s-embed-model").value.trim(),
      reranker_model:     document.getElementById("s-rerank-model").value.trim(),
      embedding_dimensions: parseInt(document.getElementById("s-embed-dims").value),
      chunk_size:         parseInt(document.getElementById("s-chunk-size").value),
      chunk_overlap:      parseInt(document.getElementById("s-chunk-overlap").value),
      top_n_reranker:     parseInt(document.getElementById("s-top-n").value),
      top_k_no_reranker:  parseInt(document.getElementById("s-top-k").value),
      reranker_enabled:   document.getElementById("s-reranker-toggle").checked,
      temperature:        parseFloat(document.getElementById("temp-slider").value),
      max_tokens:         parseInt(document.getElementById("s-max-tokens").value),
      system_prompt:      document.getElementById("s-system-prompt").value,
      theme:              document.getElementById("s-theme").checked ? "dark" : "light",
    };
    await api.saveSettings(s);
    toast("Settings saved to " + document.getElementById("s-data-path").textContent, "success");
  } catch (e) {
    toast("Failed to save: " + e.message, "error");
  } finally {
    btn.disabled = false;
  }
}
