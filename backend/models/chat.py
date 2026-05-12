from pydantic import BaseModel
from typing import Optional

class Source(BaseModel):
    doc_id: str
    doc_name: str
    chunk_index: int
    text: str
    score: float

class Message(BaseModel):
    role: str
    content: str
    timestamp: str
    sources: list[Source] = []

class Session(BaseModel):
    id: str
    created_at: str
    messages: list[Message] = []

class ChatRequest(BaseModel):
    query: str
    session_id: str
    doc_filter: Optional[str] = None

class SessionSummary(BaseModel):
    id: str
    created_at: str
    message_count: int
    preview: str
