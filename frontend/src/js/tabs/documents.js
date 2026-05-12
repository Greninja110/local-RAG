import { api } from "../api.js";
import { toast } from "../main.js";

let selectedDocId = null;
let onDocSelect = null;

export function initDocuments(onSelect) {
  onDocSelect = onSelect;
  document.getElementById("btn-upload-files").addEventListener("click", () => {
    document.getElementById("file-input").click();
  });
  document.getElementById("file-input").addEventListener("change", handleFileUpload);
  document.getElementById("btn-paste-text").addEventListener("click", openPasteModal);
  document.getElementById("btn-paste-confirm").addEventListener("click", confirmPaste);
  document.getElementById("btn-paste-cancel").addEventListener("click", closePasteModal);
  loadDocuments();
}

export async function loadDocuments() {
  try {
    const docs = await api.listDocuments();
    renderDocList(docs);
    populateScopeSelect(docs);
  } catch (e) {
    toast("Failed to load documents: " + e.message, "error");
  }
}

function renderDocList(docs) {
  const list = document.getElementById("doc-list");
  if (!docs.length) {
    list.innerHTML = `<div class="empty-state" style="padding:24px;font-size:0.82rem">No documents yet. Upload a .txt file or paste text.</div>`;
    return;
  }
  list.innerHTML = docs.map(doc => `
    <div class="doc-item ${doc.id === selectedDocId ? 'selected' : ''}" data-id="${doc.id}">
      <div class="doc-name" title="${doc.name}">${doc.name}</div>
      <div class="doc-meta">${doc.chunk_count} chunks &middot; ${formatDate(doc.added_at)} &middot; ${doc.source}</div>
      <div class="doc-actions">
        <button class="btn btn-sm btn-secondary btn-reindex" data-id="${doc.id}">Re-index</button>
        <button class="btn btn-sm btn-danger btn-delete" data-id="${doc.id}">Delete</button>
      </div>
    </div>
  `).join("");

  list.querySelectorAll(".doc-item").forEach(el => {
    el.addEventListener("click", e => {
      if (e.target.closest(".btn")) return;
      selectDoc(el.dataset.id === selectedDocId ? null : el.dataset.id);
    });
  });
  list.querySelectorAll(".btn-delete").forEach(btn => {
    btn.addEventListener("click", e => { e.stopPropagation(); deleteDoc(btn.dataset.id); });
  });
  list.querySelectorAll(".btn-reindex").forEach(btn => {
    btn.addEventListener("click", e => { e.stopPropagation(); reindexDoc(btn.dataset.id); });
  });
}

function populateScopeSelect(docs) {
  const sel = document.getElementById("scope-select");
  const current = sel.value;
  sel.innerHTML = `<option value="">All documents</option>` +
    docs.map(d => `<option value="${d.id}" ${d.id === current ? 'selected' : ''}>${d.name}</option>`).join("");
}

function selectDoc(id) {
  selectedDocId = id;
  document.querySelectorAll(".doc-item").forEach(el => {
    el.classList.toggle("selected", el.dataset.id === id);
  });
  if (onDocSelect) onDocSelect(id);
}

async function handleFileUpload(e) {
  const files = Array.from(e.target.files);
  e.target.value = "";
  if (!files.length) return;
  const btn = document.getElementById("btn-upload-files");
  btn.disabled = true;
  btn.textContent = "Uploading...";
  try {
    const docs = await api.uploadFiles(files);
    toast(`Indexed ${docs.length} file(s)`, "success");
    await loadDocuments();
  } catch (err) {
    toast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Upload .txt files";
  }
}

function openPasteModal() {
  document.getElementById("paste-name").value = "";
  document.getElementById("paste-content").value = "";
  document.getElementById("modal-paste").classList.add("open");
  document.getElementById("paste-name").focus();
}

function closePasteModal() {
  document.getElementById("modal-paste").classList.remove("open");
}

async function confirmPaste() {
  const name = document.getElementById("paste-name").value.trim();
  const content = document.getElementById("paste-content").value.trim();
  if (!name || !content) { toast("Name and content are required.", "error"); return; }
  const btn = document.getElementById("btn-paste-confirm");
  btn.disabled = true;
  btn.textContent = "Indexing...";
  try {
    await api.pasteText(name, content);
    toast(`Indexed "${name}"`, "success");
    closePasteModal();
    await loadDocuments();
  } catch (e) {
    toast(e.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Index";
  }
}

async function deleteDoc(id) {
  if (!confirm("Delete this document and all its indexed chunks?")) return;
  try {
    await api.deleteDocument(id);
    if (selectedDocId === id) { selectedDocId = null; if (onDocSelect) onDocSelect(null); }
    toast("Document deleted", "success");
    await loadDocuments();
  } catch (e) {
    toast(e.message, "error");
  }
}

async function reindexDoc(id) {
  if (!confirm("Re-index this document with current chunk settings?")) return;
  try {
    await api.reindexDocument(id);
    toast("Document re-indexed", "success");
    await loadDocuments();
  } catch (e) {
    toast(e.message, "error");
  }
}

function formatDate(iso) {
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}
