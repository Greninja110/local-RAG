import json
from typing import AsyncIterator
from models.chat import Source
from models.settings import Settings
from services import lmstudio, qdrant_service

async def retrieve_and_rank(
    query: str,
    settings: Settings,
    doc_filter: str | None,
) -> list[Source]:
    query_emb = await lmstudio.get_embeddings(
        settings.lmstudio_url, settings.embedding_model, [query]
    )
    vector = query_emb[0]

    top_k = settings.top_n_reranker if settings.reranker_enabled else settings.top_k_no_reranker

    results = await qdrant_service.search(
        settings.qdrant_url,
        settings.qdrant_collection,
        vector,
        top_k,
        doc_filter,
    )

    sources = [
        Source(
            doc_id=r.payload["doc_id"],
            doc_name=r.payload["doc_name"],
            chunk_index=r.payload["chunk_index"],
            text=r.payload["text"],
            score=r.score,
        )
        for r in results
    ]

    if settings.reranker_enabled and sources:
        scored: list[tuple[float, Source]] = []
        for src in sources:
            s = await lmstudio.rerank_score(
                settings.lmstudio_url, settings.reranker_model, query, src.text
            )
            scored.append((s, src))
        scored.sort(key=lambda x: x[0], reverse=True)
        final_k = settings.top_k_no_reranker
        sources = [src for _, src in scored[:final_k]]
        for i, (score, src) in enumerate(scored[:final_k]):
            sources[i].score = score

    return sources

async def stream_rag_response(
    query: str,
    sources: list[Source],
    settings: Settings,
) -> AsyncIterator[str]:
    context = "\n\n---\n\n".join(
        f"[{src.doc_name}, chunk {src.chunk_index}]\n{src.text}"
        for src in sources
    )
    prompt = settings.system_prompt.replace("{context}", context).replace("{question}", query)
    messages = [{"role": "user", "content": prompt}]

    async for chunk in lmstudio.stream_chat(
        settings.lmstudio_url,
        settings.llm_model,
        messages,
        settings.temperature,
        settings.max_tokens,
    ):
        try:
            data = json.loads(chunk)
            delta = data["choices"][0]["delta"].get("content", "")
            if delta:
                yield delta
        except Exception:
            continue
