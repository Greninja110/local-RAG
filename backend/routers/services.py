from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services import lmstudio, qdrant_service
import config

router = APIRouter(prefix="/services", tags=["services"])

class ModelAction(BaseModel):
    identifier: str

@router.get("/status")
async def get_status():
    s = config.get_settings()
    lms_ok = await lmstudio.health_check(s.lmstudio_url)
    qdrant_ok = await qdrant_service.health_check(s.qdrant_url)

    loaded_models: list[dict] = []
    if lms_ok:
        try:
            loaded_models = await lmstudio.list_loaded_models(s.lmstudio_url)
        except Exception:
            pass

    loaded_ids = {m.get("id", "").lower() for m in loaded_models}

    def _is_loaded(model_id: str) -> bool:
        key = model_id.lower()
        # Bidirectional substring match — handles both shorter and longer IDs
        return any(key in mid or mid in key for mid in loaded_ids)

    return {
        "lmstudio": lms_ok,
        "qdrant": qdrant_ok,
        "models": {
            "llm":       {"id": s.llm_model,       "loaded": _is_loaded(s.llm_model)},
            "embedding": {"id": s.embedding_model,  "loaded": _is_loaded(s.embedding_model)},
            "reranker":  {"id": s.reranker_model,   "loaded": _is_loaded(s.reranker_model)},
        },
    }

@router.post("/lmstudio/start")
async def start_lmstudio_server():
    ok = await lmstudio.start_server()
    return {"started": ok}

@router.post("/models/load")
async def load_model(action: ModelAction):
    s = config.get_settings()
    try:
        result = await lmstudio.load_model(s.lmstudio_url, action.identifier)
        return {"success": True, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/models/unload")
async def unload_model(action: ModelAction):
    s = config.get_settings()
    try:
        result = await lmstudio.unload_model(s.lmstudio_url, action.identifier)
        return {"success": True, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/models/available")
async def list_available():
    s = config.get_settings()
    try:
        models = await lmstudio.list_available_models(s.lmstudio_url)
        return {"models": models}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/qdrant/ensure-collection")
async def ensure_collection():
    s = config.get_settings()
    try:
        await qdrant_service.ensure_collection(
            s.qdrant_url, s.qdrant_collection, s.embedding_dimensions
        )
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
