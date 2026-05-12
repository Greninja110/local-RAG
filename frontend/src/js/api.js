const BASE = "http://localhost:8000";

async function req(method, path, body) {
  const opts = { method, headers: { "Content-Type": "application/json" } };
  if (body !== undefined) opts.body = JSON.stringify(body);
  const r = await fetch(BASE + path, opts);
  if (!r.ok) {
    const err = await r.json().catch(() => ({ detail: r.statusText }));
    throw new Error(err.detail || r.statusText);
  }
  return r.json();
}

export const api = {
  // Settings
  getDataPath: () => req("GET", "/settings/path"),
  getSettings: () => req("GET", "/settings"),
  saveSettings: (s) => req("PUT", "/settings", s),

  // Documents
  listDocuments: () => req("GET", "/documents"),
  deleteDocument: (id) => req("DELETE", `/documents/${id}`),
  reindexDocument: (id) => req("POST", `/documents/${id}/reindex`),
  pasteText: (name, content) => req("POST", "/documents/paste", { name, content }),

  async uploadFiles(files) {
    const fd = new FormData();
    for (const f of files) fd.append("files", f);
    const r = await fetch(`${BASE}/documents/upload`, { method: "POST", body: fd });
    if (!r.ok) {
      const err = await r.json().catch(() => ({ detail: r.statusText }));
      throw new Error(err.detail || r.statusText);
    }
    return r.json();
  },

  // Chat sessions
  createSession: () => req("POST", "/chat/sessions"),
  listSessions: () => req("GET", "/chat/sessions"),
  getSession: (id) => req("GET", `/chat/sessions/${id}`),
  deleteSession: (id) => req("DELETE", `/chat/sessions/${id}`),

  // Services
  getStatus: () => req("GET", "/services/status"),
  listAvailableModels: () => req("GET", "/services/models/available"),
  startLMStudio: () => req("POST", "/services/lmstudio/start"),
  loadModel: (identifier) => req("POST", "/services/models/load", { identifier }),
  unloadModel: (identifier) => req("POST", "/services/models/unload", { identifier }),
  ensureCollection: () => req("POST", "/services/qdrant/ensure-collection"),

  // Streaming chat (returns response object for reading)
  streamChat(query, sessionId, docFilter) {
    return fetch(`${BASE}/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, session_id: sessionId, doc_filter: docFilter || null }),
    });
  },
};
