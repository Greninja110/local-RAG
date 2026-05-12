import json
import os
import sys
from pathlib import Path
from models.settings import Settings


def _get_data_dir() -> Path:
    if getattr(sys, "frozen", False):
        # Production: use %LOCALAPPDATA%\LocalRAG\data — always writable by the
        # current user regardless of whether the exe installed to Program Files
        # or %LOCALAPPDATA%. Never write next to the exe in Program Files.
        local_app_data = Path(os.environ.get("LOCALAPPDATA", Path.home()))
        return local_app_data / "LocalRAG" / "data"
    # Development: store inside the backend/ directory as before
    return Path(__file__).parent / "storage"


DATA_DIR      = _get_data_dir()
SETTINGS_FILE = DATA_DIR / "settings.json"
DOCUMENTS_FILE= DATA_DIR / "documents.json"
SESSIONS_DIR  = DATA_DIR / "sessions"
DOCS_DIR      = DATA_DIR / "docs"

for _d in (DATA_DIR, SESSIONS_DIR, DOCS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Keep STORAGE_DIR as an alias so existing imports don't break
STORAGE_DIR = DATA_DIR

_settings: Settings | None = None


def load_settings() -> Settings:
    global _settings
    if SETTINGS_FILE.exists():
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            _settings = Settings(**data)
        except Exception:
            # Corrupted file — reset to defaults
            _settings = Settings()
            save_settings(_settings)
    else:
        _settings = Settings()
        save_settings(_settings)
    return _settings


def save_settings(s: Settings) -> None:
    global _settings
    _settings = s
    SETTINGS_FILE.write_text(s.model_dump_json(indent=2), encoding="utf-8")


def get_settings() -> Settings:
    # Always reload from disk so changes saved by the frontend are picked up immediately
    return load_settings()
