"""
ingest.py — Load fancyzhx/ag_news from HuggingFace, embed with OpenAI,
            and upsert into ChromaDB.

Usage:
    python ingest.py                  # full 120K docs
    python ingest.py --limit 50000    # dev: first 50K docs
    python ingest.py --resume         # skip already-indexed IDs
    python ingest.py --limit 50000 --resume
"""

import argparse
import hashlib
import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

import chromadb
import numpy as np
from datasets import load_dataset
from dotenv import load_dotenv
from openai import OpenAI
from tqdm import tqdm

load_dotenv(Path(__file__).parent.parent / ".env")

OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8001"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "ag_news")

EMBED_MODEL = "text-embedding-3-small"
EMBED_BATCH_SIZE = 100         # OpenAI batch limit
UPSERT_BATCH_SIZE = 500        # ChromaDB upsert batch

LABEL_MAP = {0: "World", 1: "Sports", 2: "Business", 3: "Sci/Tech"}

# Synthetic deterministic date: hash doc ID into 2020-2023 range
_DATE_ORIGIN = date(2020, 1, 1)
_DATE_RANGE_DAYS = (date(2023, 12, 31) - _DATE_ORIGIN).days


def synthetic_date(doc_id: str) -> str:
    h = int(hashlib.md5(doc_id.encode()).hexdigest(), 16)
    return (_DATE_ORIGIN + timedelta(days=h % _DATE_RANGE_DAYS)).isoformat()


def get_existing_ids(collection: chromadb.Collection) -> set[str]:
    """Fetch all existing IDs from ChromaDB (paginated)."""
    existing: set[str] = set()
    offset = 0
    batch_size = 10_000
    while True:
        result = collection.get(include=[], limit=batch_size, offset=offset)
        ids = result["ids"]
        if not ids:
            break
        existing.update(ids)
        offset += batch_size
        print(f"  fetched {len(existing)} existing IDs...", end="\r")
    return existing


def embed_batch(client: OpenAI, texts: list[str]) -> list[list[float]]:
    """Call OpenAI embeddings API and return list of embedding vectors."""
    response = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in response.data]


def main(limit: Optional[int], resume: bool) -> None:
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
    chroma_client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)

    print(f"Connected to ChromaDB at {CHROMA_HOST}:{CHROMA_PORT}")

    collection = chroma_client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )

    # Load dataset
    print("Loading fancyzhx/ag_news from HuggingFace...")
    dataset = load_dataset("fancyzhx/ag_news", split="train")
    if limit:
        dataset = dataset.select(range(min(limit, len(dataset))))
    total = len(dataset)
    print(f"Loaded {total:,} documents")

    # Resume: fetch existing IDs
    existing_ids: set[str] = set()
    if resume:
        print("Resume mode: fetching existing IDs from ChromaDB...")
        existing_ids = get_existing_ids(collection)
        print(f"\nFound {len(existing_ids):,} existing IDs — will skip these")

    # Prepare all docs
    ids, texts, metadatas = [], [], []
    for i, row in enumerate(dataset):
        doc_id = f"ag_{i:07d}"
        if doc_id in existing_ids:
            continue
        label_int = int(row["label"])
        category = LABEL_MAP[label_int]
        title_end = row["text"].find(". ")
        title = row["text"][:title_end] if title_end > 0 else row["text"][:80]
        ids.append(doc_id)
        texts.append(row["text"])
        metadatas.append(
            {
                "category": category,
                "title": title,
                "date": synthetic_date(doc_id),
                "source": f"ag_news_{category.lower().replace('/', '_')}",
                "label": label_int,
            }
        )

    to_index = len(ids)
    skipped = total - to_index
    print(f"To index: {to_index:,}  |  Skipped (existing): {skipped:,}")

    if to_index == 0:
        print("Nothing to index. Use --resume to skip existing or omit it to re-index.")
        return

    # Embed in batches and upsert
    upsert_ids, upsert_docs, upsert_metas, upsert_embeddings = [], [], [], []
    failed = 0

    with tqdm(total=to_index, unit="doc", desc="Embedding+Upserting") as pbar:
        for batch_start in range(0, to_index, EMBED_BATCH_SIZE):
            batch_ids = ids[batch_start : batch_start + EMBED_BATCH_SIZE]
            batch_texts = texts[batch_start : batch_start + EMBED_BATCH_SIZE]
            batch_metas = metadatas[batch_start : batch_start + EMBED_BATCH_SIZE]

            # Retry logic for transient API errors
            for attempt in range(3):
                try:
                    embeddings = embed_batch(openai_client, batch_texts)
                    break
                except Exception as e:
                    if attempt == 2:
                        print(f"\nFailed to embed batch {batch_start}: {e}")
                        failed += len(batch_ids)
                        pbar.update(len(batch_ids))
                        embeddings = None
                        break
                    time.sleep(2 ** attempt)

            if embeddings is None:
                continue

            upsert_ids.extend(batch_ids)
            upsert_docs.extend(batch_texts)
            upsert_metas.extend(batch_metas)
            upsert_embeddings.extend(embeddings)

            # Flush upsert buffer
            if len(upsert_ids) >= UPSERT_BATCH_SIZE:
                collection.upsert(
                    ids=upsert_ids,
                    documents=upsert_docs,
                    metadatas=upsert_metas,
                    embeddings=upsert_embeddings,
                )
                upsert_ids, upsert_docs, upsert_metas, upsert_embeddings = [], [], [], []

            pbar.update(len(batch_ids))

    # Flush remaining
    if upsert_ids:
        collection.upsert(
            ids=upsert_ids,
            documents=upsert_docs,
            metadatas=upsert_metas,
            embeddings=upsert_embeddings,
        )

    final_count = collection.count()
    print(f"\nDone. ChromaDB collection '{CHROMA_COLLECTION}' now has {final_count:,} documents.")
    if failed:
        print(f"WARNING: {failed} documents failed to embed and were skipped.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest AG News into ChromaDB")
    parser.add_argument("--limit", type=int, default=None, help="Max docs to index (default: all)")
    parser.add_argument("--resume", action="store_true", help="Skip docs already in ChromaDB")
    args = parser.parse_args()
    main(limit=args.limit, resume=args.resume)
