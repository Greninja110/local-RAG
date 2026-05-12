from fastapi import APIRouter
from models.settings import Settings
from services import qdrant_service
import config

router = APIRouter(prefix="/settings", tags=["settings"])

@router.get("/path")
async def get_data_path():
    return {
        "data_dir": str(config.DATA_DIR),
        "settings_file": str(config.SETTINGS_FILE),
        "sessions_dir": str(config.SESSIONS_DIR),
    }

@router.get("", response_model=Settings)
async def get_settings():
    return config.get_settings()

@router.put("", response_model=Settings)
async def update_settings(new_settings: Settings):
    config.save_settings(new_settings)
    qdrant_service.reset_client()
    return new_settings
