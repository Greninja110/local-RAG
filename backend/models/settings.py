from pydantic import BaseModel

DEFAULT_SYSTEM_PROMPT = """You are a helpful assistant. Answer the question using only the context provided below. If the answer cannot be found in the context, say "I don't have enough information to answer this question."

Context:
{context}

Question: {question}

Answer:"""

class Settings(BaseModel):
    lmstudio_url: str = "http://localhost:1234"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "local_rag"
    llm_model: str = "nvidia/nemotron-3-nano-4b-instruct"
    embedding_model: str = "qwen/qwen3-embedding-0.6b"
    reranker_model: str = "devquasar/qwen3-reranker-0.6b"
    embedding_dimensions: int = 1024
    chunk_size: int = 400
    chunk_overlap: int = 50
    top_n_reranker: int = 10
    top_k_no_reranker: int = 5
    reranker_enabled: bool = True
    temperature: float = 0.3
    max_tokens: int = 1024
    theme: str = "dark"
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
