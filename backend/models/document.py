from pydantic import BaseModel
from typing import Literal
from datetime import datetime

class Document(BaseModel):
    id: str
    name: str
    chunk_count: int
    added_at: str
    source: Literal["file", "paste"]

class DocumentStore(BaseModel):
    documents: list[Document] = []

class IngestTextRequest(BaseModel):
    name: str
    content: str
