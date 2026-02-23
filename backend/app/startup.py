"""Startup logic: fetch corpus from ChromaDB and build BM25 index."""

import logging

from .bm25_index import bm25_index
from .chroma_client import get_collection

logger = logging.getLogger(__name__)

FETCH_BATCH_SIZE = 10_000


def build_bm25_index() -> int:
    """
    Fetch all documents from ChromaDB (paginated to avoid the default limit=100)
    and build the in-memory BM25 index.

    Returns the number of documents indexed.
    """
    collection = get_collection()
    all_ids: list[str] = []
    all_docs: list[str] = []
    offset = 0

    logger.info("Fetching corpus from ChromaDB for BM25 index build...")

    while True:
        batch = collection.get(
            include=["documents", "metadatas"],
            limit=FETCH_BATCH_SIZE,
            offset=offset,
        )
        ids = batch["ids"]
        if not ids:
            break
        all_ids.extend(ids)
        all_docs.extend(batch["documents"] or [])
        offset += FETCH_BATCH_SIZE
        logger.info(f"  Fetched {len(all_ids):,} documents so far...")

    n = len(all_ids)
    if n == 0:
        logger.warning("ChromaDB collection is empty — BM25 index will be empty.")
    else:
        logger.info(f"Building BM25 index from {n:,} documents...")
        bm25_index.build(all_ids, all_docs)
        logger.info("BM25 index built successfully.")

    return n
