import httpx
import subprocess
from typing import AsyncIterator

async def health_check(base_url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(f"{base_url}/v1/models")
            return r.status_code == 200
    except Exception:
        return False

async def start_server() -> bool:
    try:
        subprocess.Popen(
            ["lms", "server", "start"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=True,
        )
        return True
    except Exception:
        return False

async def list_loaded_models(base_url: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=5.0) as client:
        r = await client.get(f"{base_url}/v1/models")
        r.raise_for_status()
        return r.json().get("data", [])

async def list_available_models(base_url: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{base_url}/api/v0/models")
            r.raise_for_status()
            return r.json().get("data", [])
    except Exception:
        return []

async def load_model(base_url: str, identifier: str) -> dict:
    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await client.post(
            f"{base_url}/api/v0/models/load",
            json={"identifier": identifier},
        )
        r.raise_for_status()
        return r.json()

async def unload_model(base_url: str, identifier: str) -> dict:
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.post(
            f"{base_url}/api/v0/models/unload",
            json={"identifier": identifier},
        )
        r.raise_for_status()
        return r.json()

async def get_embeddings(base_url: str, model: str, texts: list[str]) -> list[list[float]]:
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            f"{base_url}/v1/embeddings",
            json={"model": model, "input": texts},
        )
        r.raise_for_status()
        data = r.json()
        return [item["embedding"] for item in data["data"]]

async def stream_chat(
    base_url: str,
    model: str,
    messages: list[dict],
    temperature: float,
    max_tokens: int,
) -> AsyncIterator[str]:
    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream(
            "POST",
            f"{base_url}/v1/chat/completions",
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    payload = line[6:]
                    if payload.strip() == "[DONE]":
                        return
                    yield payload

async def rerank_score(base_url: str, model: str, query: str, document: str) -> float:
    prompt = (
        "<|im_start|>system\n"
        "Judge whether the Document meets the requirements based on the Query and the Instruct provided by user, answer True or False.\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "<Instruct>: Given a query, retrieve relevant passages that answer the query\n"
        f"<Query>: {query}\n"
        f"<Document>: {document}\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>\n\n</think>\n\n"
    )
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{base_url}/v1/completions",
                json={
                    "model": model,
                    "prompt": prompt,
                    "max_tokens": 1,
                    "temperature": 0,
                    "logprobs": 5,
                },
            )
            r.raise_for_status()
            data = r.json()
            logprobs = data["choices"][0].get("logprobs", {})
            top_logprobs = logprobs.get("top_logprobs", [{}])
            if top_logprobs:
                token_probs = top_logprobs[0]
                true_prob = token_probs.get("True", token_probs.get(" True", -20))
                false_prob = token_probs.get("False", token_probs.get(" False", -20))
                import math
                true_e = math.exp(true_prob)
                false_e = math.exp(false_prob)
                return true_e / (true_e + false_e)
            text = data["choices"][0]["text"].strip().lower()
            return 1.0 if text.startswith("true") else 0.0
    except Exception:
        return 0.0
