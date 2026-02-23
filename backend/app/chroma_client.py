"""ChromaDB HTTP client — singleton wrapper."""

import os
from functools import lru_cache

import chromadb
from chromadb import Collection

CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8001"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "ag_news")


@lru_cache(maxsize=1)
def get_chroma_client() -> chromadb.HttpClient:
    return chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)


def get_collection() -> Collection:
    client = get_chroma_client()
    # Pass embedding_function=None so ChromaDB never tries to auto-embed
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        embedding_function=None,  # type: ignore[arg-type]
        metadata={"hnsw:space": "cosine"},
    )
