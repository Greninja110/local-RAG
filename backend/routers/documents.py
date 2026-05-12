import json
import uuid
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from models.document import Document, DocumentStore, IngestTextRequest
from services import lmstudio, qdrant_service
from services.chunker import chunk_text
import config

router = APIRouter(prefix="/documents", tags=["documents"])

def _load_store() -> DocumentStore:
    if config.DOCUMENTS_FILE.exists():
        return DocumentStore(**json.loads(config.DOCUMENTS_FILE.read_text(encoding="utf-8")))
    return DocumentStore()

def _save_store(store: DocumentStore) -> None:
    config.DOCUMENTS_FILE.write_text(store.model_dump_json(indent=2), encoding="utf-8")

def _content_path(doc_id: str) -> Path:
    return config.DOCS_DIR / f"{doc_id}.txt"

async def _ingest(name: str, content: str, source: str, doc_id: str | None = None) -> Document:
    s = config.get_settings()
    await qdrant_service.ensure_collection(s.qdrant_url, s.qdrant_collection, s.embedding_dimensions)
    chunks = chunk_text(content, s.chunk_size, s.chunk_overlap)
    if not chunks:
        raise HTTPException(status_code=400, detail="No text content found after chunking.")
    embeddings = await lmstudio.get_embeddings(s.lmstudio_url, s.embedding_model, chunks)
    did = doc_id or str(uuid.uuid4())
    await qdrant_service.upsert_chunks(
        s.qdrant_url, s.qdrant_collection, did, name, chunks, embeddings
    )
    _content_path(did).write_text(content, encoding="utf-8")
    doc = Document(
        id=did,
        name=name,
        chunk_count=len(chunks),
        added_at=datetime.now().isoformat(),
        source=source,
    )
    return doc

@router.get("", response_model=list[Document])
async def list_documents():
    return _load_store().documents

@router.post("/upload", response_model=list[Document])
async def upload_files(files: list[UploadFile] = File(...)):
    results = []
    for f in files:
        if not f.filename.endswith(".txt"):
            raise HTTPException(status_code=400, detail=f"{f.filename} is not a .txt file.")
        content = (await f.read()).decode("utf-8", errors="replace")
        doc = await _ingest(f.filename, content, "file")
        store = _load_store()
        store.documents.append(doc)
        _save_store(store)
        results.append(doc)
    return results

@router.post("/paste", response_model=Document)
async def paste_text(req: IngestTextRequest):
    doc = await _ingest(req.name, req.content, "paste")
    store = _load_store()
    store.documents.append(doc)
    _save_store(store)
    return doc

@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    s = config.get_settings()
    store = _load_store()
    original_count = len(store.documents)
    store.documents = [d for d in store.documents if d.id != doc_id]
    if len(store.documents) == original_count:
        raise HTTPException(status_code=404, detail="Document not found.")
    await qdrant_service.delete_by_doc_id(s.qdrant_url, s.qdrant_collection, doc_id)
    content_file = _content_path(doc_id)
    if content_file.exists():
        content_file.unlink()
    _save_store(store)
    return {"deleted": doc_id}

@router.post("/{doc_id}/reindex", response_model=Document)
async def reindex_document(doc_id: str):
    s = config.get_settings()
    store = _load_store()
    existing = next((d for d in store.documents if d.id == doc_id), None)
    if not existing:
        raise HTTPException(status_code=404, detail="Document not found.")
    content_file = _content_path(doc_id)
    if not content_file.exists():
        raise HTTPException(status_code=404, detail="Original content not found on disk.")
    content = content_file.read_text(encoding="utf-8")
    await qdrant_service.delete_by_doc_id(s.qdrant_url, s.qdrant_collection, doc_id)
    doc = await _ingest(existing.name, content, existing.source, doc_id=doc_id)
    store.documents = [doc if d.id == doc_id else d for d in store.documents]
    _save_store(store)
    return doc
