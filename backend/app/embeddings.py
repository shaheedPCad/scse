"""OpenAI embeddings with async support and LRU caching."""

import asyncio
import os
from functools import lru_cache

from openai import OpenAI

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
EMBED_MODEL = "text-embedding-3-small"

_sync_client: OpenAI | None = None


def _get_sync_client() -> OpenAI:
    global _sync_client
    if _sync_client is None:
        _sync_client = OpenAI(api_key=OPENAI_API_KEY)
    return _sync_client


@lru_cache(maxsize=4096)
def _cached_embedding(text: str) -> list[float]:
    """Synchronous LRU-cached embedding."""
    client = _get_sync_client()
    response = client.embeddings.create(model=EMBED_MODEL, input=[text])
    return response.data[0].embedding


async def get_embedding(text: str) -> list[float]:
    """Async embedding — offloads to thread pool (non-blocking for cache miss;
    negligible overhead for cache hit since lru_cache is pure Python O(1))."""
    return await asyncio.to_thread(_cached_embedding, text)
