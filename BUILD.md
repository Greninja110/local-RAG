# BUILD.md — Release Build Guide for Local RAG

## Prerequisites

Before building, make sure the following are installed on your Windows machine:

- [Rust + cargo](https://rustup.rs/) — stable toolchain
- [Python 3.11+](https://python.org) — native Windows (not WSL2)
- [Node.js](https://nodejs.org) — only needed if Tauri CLI is npm-based (skip if using `cargo tauri`)
- Tauri CLI via cargo — verify with `cargo tauri --version`

---

## Step 1 — Set up the Python virtual environment

Run from the repo root in PowerShell:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install pyinstaller
```

---

## Step 2 — Bundle the Python backend with PyInstaller

Still inside `backend/` with the venv active:

```powershell
pyinstaller local-rag-backend.spec --noconfirm --clean
```

This produces:

```
backend/dist/local-rag-backend.exe
```

> **Note:** The first run may take 2–5 minutes. PyInstaller bundles Python, FastAPI, uvicorn, httpx, qdrant-client and all dependencies into a single `.exe`. The `console=False` flag in the spec means no terminal window appears when it runs.

---

## Step 3 — Copy the sidecar binary into Tauri

Tauri requires the binary to be named with the exact Windows target triple. Run from inside `backend/` (where you already are after Step 2):

```powershell
New-Item -ItemType Directory -Force -Path ..\frontend\src-tauri\binaries

Copy-Item `
  dist\local-rag-backend.exe `
  ..\frontend\src-tauri\binaries\local-rag-backend-x86_64-pc-windows-msvc.exe
```

---

## Step 4 — Generate icons (skip if already done)

If `frontend/src-tauri/icons/icon.ico` does not exist yet:

```powershell
cd frontend
python create_icons.py
cd ..
```

---

## Step 5 — Build the Tauri release

```powershell
cd frontend
cargo tauri build
```

This compiles the Rust shell in release mode and produces two Windows installers:

```
frontend\src-tauri\target\release\bundle\nsis\Local RAG_0.1.0_x64-setup.exe
frontend\src-tauri\target\release\bundle\msi\Local RAG_0.1.0_x64_en-US.msi
```

> **Note:** The first Tauri build downloads and compiles ~400 Rust crates. Expect 10–20 minutes. Subsequent builds are much faster.

---

## Which installer to use

| File | Use case |
|---|---|
| `Local RAG_0.1.0_x64-setup.exe` (NSIS) | General use — installs for current user, no admin required |
| `Local RAG_0.1.0_x64_en-US.msi` (MSI) | Enterprise / silent installs via GPO or MDM |

---

## What the installed app does at launch

1. Tauri shell starts and immediately spawns `local-rag-backend.exe` as a hidden background process.
2. The backend auto-starts Qdrant via Docker if it is not already running.
3. All user data (settings, sessions, documents) is written to `%APPDATA%\LocalRAG\storage\` — never inside Program Files.
4. When the app window is closed, the backend process is killed automatically.

---

## Rebuilding after code changes

| What changed | Steps to redo |
|---|---|
| Python backend only | Steps 2 → 3 → 5 |
| Frontend JS / HTML only | Step 5 only |
| Rust / Tauri config | Step 5 only |
| Everything | Steps 2 → 3 → 5 |

---

## Troubleshooting

**PyInstaller missing imports at runtime**
Add the missing module to `hiddenimports` in `backend/local-rag-backend.spec`, then redo Steps 2 → 3 → 5.

**`local-rag-backend sidecar not found` error in Tauri**
The binary was not copied or the name does not match the triple. Redo Step 3 exactly as written.

**Cargo build fails on `tauri-plugin-shell`**
Run `cargo update` inside `frontend/src-tauri/` to pull the latest compatible version.

**Backend port 8000 already in use after a crash**
```powershell
netstat -ano | findstr :8000
taskkill /PID <pid> /F
```
