"""Entry point used by PyInstaller. Do not use for development."""
import sys
import os
import logging
from pathlib import Path

# In frozen mode, log to APPDATA so we can debug issues
if getattr(sys, "frozen", False):
    log_dir = Path(os.environ.get("APPDATA", Path.home())) / "LocalRAG"
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(log_dir / "backend.log"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

# Import app directly — string-based "main:app" breaks in PyInstaller frozen mode
from main import app
import uvicorn

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
