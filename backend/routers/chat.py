import json
import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from models.chat import ChatRequest, Session, SessionSummary, Message, Source
from services import rag
import config

router = APIRouter(prefix="/chat", tags=["chat"])

def _session_path(session_id: str):
    return config.SESSIONS_DIR / f"{session_id}.json"

def _load_session(session_id: str) -> Session:
    path = _session_path(session_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Session not found.")
    return Session(**json.loads(path.read_text(encoding="utf-8")))

def _save_session(session: Session) -> None:
    _session_path(session.id).write_text(session.model_dump_json(indent=2), encoding="utf-8")

@router.post("/sessions", response_model=Session)
async def create_session():
    session = Session(
        id=str(uuid.uuid4()),
        created_at=datetime.now().isoformat(),
    )
    _save_session(session)
    return session

@router.get("/sessions", response_model=list[SessionSummary])
async def list_sessions():
    summaries = []
    for path in sorted(config.SESSIONS_DIR.glob("*.json"), reverse=True):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            session = Session(**data)
            first_user = next(
                (m.content for m in session.messages if m.role == "user"), ""
            )
            summaries.append(
                SessionSummary(
                    id=session.id,
                    created_at=session.created_at,
                    message_count=len(session.messages),
                    preview=first_user[:80] if first_user else "Empty session",
                )
            )
        except Exception:
            continue
    return summaries

@router.get("/sessions/{session_id}", response_model=Session)
async def get_session(session_id: str):
    return _load_session(session_id)

@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    path = _session_path(session_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Session not found.")
    path.unlink()
    return {"deleted": session_id}

@router.post("/stream")
async def stream_chat(req: ChatRequest):
    settings = config.get_settings()
    session = _load_session(req.session_id)

    sources: list[Source] = []
    full_answer = ""

    async def event_generator():
        nonlocal sources, full_answer

        try:
            sources = await rag.retrieve_and_rank(req.query, settings, req.doc_filter)
            sources_payload = [s.model_dump() for s in sources]
            yield f"data: {json.dumps({'type': 'sources', 'sources': sources_payload})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
            return

        try:
            async for token in rag.stream_rag_response(req.query, sources, settings):
                full_answer += token
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
            return

        now = datetime.now().isoformat()
        session.messages.append(
            Message(role="user", content=req.query, timestamp=now)
        )
        session.messages.append(
            Message(role="assistant", content=full_answer, timestamp=now, sources=sources)
        )
        _save_session(session)

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
