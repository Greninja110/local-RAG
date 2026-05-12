from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    ScoredPoint,
)
import uuid

_client: AsyncQdrantClient | None = None

def get_client(url: str) -> AsyncQdrantClient:
    global _client
    if _client is None:
        _client = AsyncQdrantClient(url=url)
    return _client

def reset_client() -> None:
    global _client
    _client = None

async def health_check(url: str) -> bool:
    try:
        client = get_client(url)
        await client.get_collections()
        return True
    except Exception:
        return False

async def ensure_collection(url: str, collection: str, dimensions: int) -> None:
    client = get_client(url)
    existing = [c.name for c in (await client.get_collections()).collections]
    if collection not in existing:
        await client.create_collection(
            collection_name=collection,
            vectors_config=VectorParams(size=dimensions, distance=Distance.COSINE),
        )

async def upsert_chunks(
    url: str,
    collection: str,
    doc_id: str,
    doc_name: str,
    chunks: list[str],
    embeddings: list[list[float]],
) -> None:
    client = get_client(url)
    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=emb,
            payload={
                "doc_id": doc_id,
                "doc_name": doc_name,
                "chunk_index": i,
                "text": chunk,
            },
        )
        for i, (chunk, emb) in enumerate(zip(chunks, embeddings))
    ]
    await client.upsert(collection_name=collection, points=points)

async def search(
    url: str,
    collection: str,
    query_vector: list[float],
    top_k: int,
    doc_filter: str | None = None,
) -> list[ScoredPoint]:
    client = get_client(url)
    query_filter = None
    if doc_filter:
        query_filter = Filter(
            must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_filter))]
        )
    return await client.search(
        collection_name=collection,
        query_vector=query_vector,
        limit=top_k,
        query_filter=query_filter,
        with_payload=True,
    )

async def delete_by_doc_id(url: str, collection: str, doc_id: str) -> None:
    client = get_client(url)
    await client.delete(
        collection_name=collection,
        points_selector=Filter(
            must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]
        ),
    )
