# Local RAG — Private AI Document Assistant

A fully local, privacy-first Retrieval-Augmented Generation (RAG) desktop application. Upload your text documents, ask questions in natural language, and get streamed answers grounded in your own content — no cloud, no API keys, no data leaving your machine. Built as a native Windows desktop app powered by Rust, Tauri, Python, and local AI models served through LM Studio.

> **Current scope:** Text documents (`.txt`) only. PDF, image, and multi-modal support is planned for the next phase once the text pipeline is stable.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Desktop shell | Rust + Tauri 2.x |
| Frontend UI | Vanilla JS (ES Modules), CSS Variables |
| Backend API | Python 3.11+ · FastAPI · Uvicorn |
| Vector database | Qdrant (Docker) |
| LLM inference | LM Studio (OpenAI-compatible API) |
| Embedding model | Qwen3-Embedding-0.6B-GGUF |
| Re-ranking model | Qwen3-Reranker-0.6B-GGUF (Q8_0) |
| LLM model | nvidia/nemotron-3-nano-4b-instruct |
| HTTP client | httpx (async) |
| Data validation | Pydantic v2 |

---

## Quick Start

### Prerequisites
- Windows 10/11
- [Rust + cargo](https://rustup.rs/)
- [Python 3.11+](https://python.org) (native Windows, **not WSL2**)
- [Docker Desktop](https://docs.docker.com/desktop/windows/) — set to **"Start on login"**, **"Open dashboard on startup" disabled**
- [LM Studio](https://lmstudio.ai/) with the three models downloaded (LLM, Embedding, Re-ranker)

### One-time setup

```powershell
# 1. Generate Tauri icons
cd frontend
python create_icons.py

# 2. Create Python virtual environment
cd ..\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Run

```powershell
# Terminal 1 — Backend
cd backend
.venv\Scripts\activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Frontend
cd frontend
cargo tauri dev
```

### LM Studio auto-start (optional but recommended)

**Method 1 — Windows startup folder:**
1. Press `Win + R` → type `shell:startup` → Enter
2. Create a shortcut to `lms.exe` in that folder
3. In LM Studio → Settings → enable **"Start server on app launch"**

**Method 2 — The app does it for you:**
The Services tab has a **"Start LM Studio Server"** button which runs `lms server start` via CLI if the server is unreachable.

---

## Detailed Description

### What it does

Local RAG is a desktop application that lets you build a private, searchable knowledge base from your own documents and query it using a local large language model. Every component runs on your own machine — no internet connection required after initial model downloads.

You add documents (via file upload or paste), the app chunks and embeds them into a local Qdrant vector database, and when you ask a question it retrieves the most relevant chunks, optionally re-ranks them for better precision, constructs a prompt, and streams the LLM's answer back to you token-by-token — just like ChatGPT, but completely offline.

---

### Complete Application Flow

#### 1. Document Ingestion
When a document is added (`.txt` file upload or paste text):
1. The raw text is **paragraph-aware chunked** — split on `\n\n`, then grouped into chunks up to the configured token budget (~400 tokens by default, estimated at 4 chars/token). Oversized paragraphs are further split on sentence boundaries. Each chunk carries overlap from the previous chunk for continuity.
2. All chunks are sent to **Qwen3-Embedding-0.6B** via LM Studio's `/v1/embeddings` endpoint, producing 1024-dimensional vectors.
3. Vectors + metadata (`doc_id`, `doc_name`, `chunk_index`, `text`) are upserted into Qdrant under a single collection (`local_rag` by default).
4. The **original raw text** is saved to `storage/docs/{doc_id}.txt` — this enables re-indexing when chunk settings change without needing to re-upload.
5. Document metadata (name, chunk count, timestamp, source) is appended to `storage/documents.json`.

#### 2. Querying (RAG Pipeline)
When a user submits a question:
1. The query is embedded using the same **Qwen3-Embedding** model.
2. Qdrant performs a **cosine similarity search** returning the top-N chunks (N configurable; optionally filtered to a single document).
3. **If re-ranker is ON:** Each retrieved chunk is scored against the query using **Qwen3-Reranker-0.6B** — a cross-encoder that uses Qwen3's chat format with `<|im_start|>` tokens and reads the logprobs of the "True"/"False" tokens to produce a continuous relevance score. The top-K highest-scoring chunks are kept.
4. **If re-ranker is OFF:** The top-K chunks from Qdrant are used directly.
5. Retrieved chunks are formatted into the **system prompt template** (fully customisable in Settings), replacing `{context}` and `{question}` placeholders.
6. The prompt is sent to **nvidia/nemotron-3-nano-4b-instruct** via LM Studio's `/v1/chat/completions` with `stream: true`.
7. The backend forwards tokens as **Server-Sent Events** to the Tauri frontend the moment they arrive.
8. The frontend renders tokens as they stream. Once complete, the full exchange (including source chunks with relevance scores) is saved to the session's JSON file.

#### 3. Session Management
Each chat session is a standalone JSON file in `storage/sessions/{uuid}.json`. Sessions are listed newest-first in the UI. Clicking a past session replays its full message history. Starting a new session creates a fresh JSON file — old sessions are never mutated.

---

### UI Structure

The app has a collapsible left sidebar with three tabs:

**Tab 1 — Chat & Docs** (landing page)
- Left panel: Document list showing all indexed documents with chunk count and date. Per-document **Delete** and **Re-index** buttons. Upload button (multi-file `.txt` selection) and **Paste text** button (opens modal with name + content fields).
- Right panel: Session dropdown (switch between or create sessions) + streaming chat interface. A **"Search in"** dropdown scopes retrieval to a specific document or all documents. Answered messages show a collapsed **Sources** panel listing which document chunks were used and their relevance scores.

**Tab 2 — Services**
- Live status cards for: LM Studio Server, Qdrant, LLM Model, Embedding Model, Re-ranker Model — each with green/amber/red indicators.
- **Load / Unload** buttons per model. After clicking Load, the dot pulses amber and the app polls every 3 seconds for up to 90 seconds until the model appears as loaded in LM Studio.
- **Discover Models** button — fetches LM Studio's `/api/v0/models` and shows every downloaded model with its exact identifier string (copy-to-clipboard). Essential for finding the right identifier to paste into Settings.
- **Start LM Studio Server** button — appears when LM Studio is unreachable, runs `lms server start` via CLI.
- **Init Qdrant Collection** button — creates the vector collection if it doesn't exist yet.
- Status auto-refreshes every 8 seconds.

**Tab 3 — Settings** (all persisted to `storage/settings.json`)
- Connection URLs: LM Studio, Qdrant
- Model identifiers: LLM, Embedding, Re-ranker (must match LM Studio's exact ID)
- Embedding dimensions (1024 for Qwen3-Embedding-0.6B)
- Chunking: chunk size (tokens), overlap (tokens)
- Retrieval: top-N (re-ranker ON), top-K (re-ranker OFF)
- Re-ranker toggle (on/off)
- Generation: temperature slider (0.0–1.0), max output tokens
- System prompt template (fully editable, uses `{context}` and `{question}` placeholders)
- Theme toggle (dark/light)

---

### Infrastructure Auto-management

**Qdrant (Docker):**
On every backend startup, `main.py`'s lifespan function:
1. Pings `localhost:6333` — skips everything if already up.
2. Runs `docker start qdrant` to wake a stopped existing container.
3. If that fails, runs `docker rm -f qdrant` + `docker run -d --name qdrant -p 6333:6333 qdrant/qdrant`.
4. Polls every second for up to 60 seconds until healthy.
5. A background **watchdog task** checks Qdrant every 15 seconds and repeats the restart sequence if it ever goes offline mid-session.

**LM Studio:**
The backend exposes a `/services/lmstudio/start` endpoint that calls `lms server start`. The Services tab surfaces this as the "Start LM Studio Server" button with a status indicator that polls every 8 seconds.

---

### Design Decisions Worth Knowing

- **Single Qdrant collection** — all documents share one collection. Per-document search uses Qdrant's payload filter on `doc_id`, not separate collections. This keeps management simple and allows cross-document search by default.
- **Original content stored on disk** — `storage/docs/{doc_id}.txt` is kept so re-indexing works when chunk settings change. Without it, re-indexing would require re-upload.
- **Re-ranker uses logprobs** — the Qwen3-Reranker cross-encoder is prompted with its native `<|im_start|>` chat format. Relevance is read from the logprobs of the first generated token ("True" vs "False") rather than parsing text, giving a continuous score. Falls back to text parsing if logprobs are unavailable.
- **Streaming via SSE** — the backend `/chat/stream` endpoint yields three event types: `sources` (emitted before generation starts), `token` (each streaming token), and `done` (signals session save complete).
- **No bundling yet** — the Python backend runs as a separate process (FastAPI + uvicorn). Tauri bundles only the Rust/HTML shell. A future phase will bundle the Python backend as a sidecar using PyInstaller for single-executable distribution.

---

## Planned Future Expansions

### Phase 2 — Rich document types
- **PDF ingestion** — extract text layer with `pdfplumber` or `pypdf`; fall back to OCR with `pytesseract` for scanned PDFs
- **Image ingestion** — extract embedded text via OCR; later, use a vision-language model for image understanding
- **DOCX / Markdown** — via `python-docx` and standard markdown parsers
- **Web URL ingestion** — fetch + clean HTML content, ingest as a named document

### Phase 3 — RAG quality improvements
- **Hybrid search** — combine dense vector search with BM25 sparse retrieval (Qdrant supports both) for better recall on keyword-heavy queries
- **Hierarchical chunking** — store both fine-grained and coarse-grained chunks; retrieve fine, send coarse to LLM
- **Metadata filtering** — tag documents by date, author, category and filter in the query UI
- **Conversation-aware retrieval** — embed the full conversation context, not just the latest turn, for multi-turn Q&A

### Phase 4 — UX & management
- **Named conversation threads** — multiple named sessions per workspace, not just a flat list
- **Document collections / workspaces** — group documents into named projects with separate Qdrant collections
- **Folder watcher** — point the app at a directory; auto-index new/modified `.txt` files
- **Export conversations** — save Q&A sessions as Markdown or PDF

### Phase 5 — Distribution
- **Single-binary packaging** — bundle the Python FastAPI backend using PyInstaller as a Tauri sidecar; ship one `.exe` installer
- **Auto-update** — Tauri's built-in updater for desktop app releases

---

## Qdrant Dashboard

Once Qdrant is running, a built-in web UI is available at:

```
http://localhost:6333/dashboard
```

Browse collections, inspect individual chunks and their payloads, run test vector searches, and monitor memory usage — no extra installation required.

---

## Project Structure

```
Local-RAG/
├── backend/
│   ├── main.py               # FastAPI app, Qdrant auto-start, watchdog
│   ├── config.py             # Settings load/save, storage paths
│   ├── requirements.txt
│   ├── models/               # Pydantic models (settings, document, chat)
│   ├── routers/              # HTTP endpoints (documents, chat, services, settings)
│   ├── services/             # Business logic (lmstudio, qdrant, chunker, rag)
│   └── storage/              # Runtime data (gitignored)
│       ├── settings.json
│       ├── documents.json
│       ├── docs/             # Original document text per doc_id
│       └── sessions/         # Per-session chat JSON files
└── frontend/
    ├── create_icons.py       # One-time icon generator (stdlib only)
    ├── src/
    │   ├── index.html
    │   ├── styles/main.css   # CSS variables, dark/light themes
    │   └── js/
    │       ├── api.js        # All fetch() calls to backend
    │       ├── main.js       # Boot, tab routing, SSE streaming, session management
    │       └── tabs/         # documents.js · services.js · settings.js
    └── src-tauri/            # Rust/Tauri shell (minimal — no Rust commands used)
```
