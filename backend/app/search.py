"""Hybrid search orchestration: BM25 + vector → RRF → cosine rerank."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from .bm25_index import bm25_index
from .chroma_client import get_collection
from .embeddings import get_embedding
from .models import FacetCount, SearchFacets, SearchFilters, SearchResult
from .reranker import cosine_rerank

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=4)

BM25_CANDIDATES = 100      # top-N from BM25
VECTOR_CANDIDATES = 100    # top-N from ChromaDB
RRF_CANDIDATES = 50        # top-N after RRF fusion
RERANK_TOP_N = 20          # final top-N after cosine rerank
RRF_K = 60                 # RRF constant


def _rrf_fuse(
    bm25_results: list[tuple[str, float]],
    chroma_ids: list[str],
    chroma_distances: list[float],
    k: int = RRF_K,
) -> dict[str, dict[str, Any]]:
    """
    Reciprocal Rank Fusion: score(doc) = Σ 1 / (k + rank)

    Returns dict: doc_id → {"rrf_score": float, "bm25_score": float, "rank_bm25": int, "rank_vector": int}
    """
    scores: dict[str, dict[str, Any]] = {}

    for rank, (doc_id, bm25_score) in enumerate(bm25_results, start=1):
        scores.setdefault(doc_id, {"rrf_score": 0.0, "bm25_score": 0.0, "vector_score": 0.0})
        scores[doc_id]["rrf_score"] += 1.0 / (k + rank)
        scores[doc_id]["bm25_score"] = bm25_score

    for rank, (doc_id, distance) in enumerate(zip(chroma_ids, chroma_distances), start=1):
        # ChromaDB cosine distance: 0 = identical, 2 = opposite
        vector_score = 1.0 - (distance / 2.0)
        scores.setdefault(doc_id, {"rrf_score": 0.0, "bm25_score": 0.0, "vector_score": 0.0})
        scores[doc_id]["rrf_score"] += 1.0 / (k + rank)
        scores[doc_id]["vector_score"] = max(scores[doc_id]["vector_score"], vector_score)

    return scores


def _apply_filters(meta: dict, filters: SearchFilters) -> bool:
    if filters.category and meta.get("category") != filters.category:
        return False
    if filters.source and meta.get("source") != filters.source:
        return False
    if filters.date_from and meta.get("date", "") < filters.date_from:
        return False
    if filters.date_to and meta.get("date", "") > filters.date_to:
        return False
    return True


def _compute_facets(results: list[dict]) -> SearchFacets:
    from collections import Counter
    cat_counter: Counter[str] = Counter()
    src_counter: Counter[str] = Counter()
    for r in results:
        meta = r.get("metadata", {})
        if cat := meta.get("category"):
            cat_counter[cat] += 1
        if src := meta.get("source"):
            src_counter[src] += 1
    return SearchFacets(
        categories=[FacetCount(value=v, count=c) for v, c in cat_counter.most_common()],
        sources=[FacetCount(value=v, count=c) for v, c in src_counter.most_common(10)],
    )


def _make_snippet(text: str, max_len: int = 300) -> str:
    return text[:max_len] + ("..." if len(text) > max_len else "")


async def hybrid_search(
    query: str,
    filters: SearchFilters,
    page: int,
    page_size: int,
    mode: str = "hybrid",
) -> tuple[list[SearchResult], int, SearchFacets]:
    """
    Run hybrid search pipeline:
      1. BM25 (CPU, run_in_executor) + Vector (ChromaDB) — parallel
      2. RRF fusion
      3. Cosine rerank
      4. Filter + paginate

    Returns (page_results, total_count, facets).
    """
    collection = get_collection()
    loop = asyncio.get_event_loop()

    # ── Step 1: Parallel retrieval ────────────────────────────────────────────
    if mode == "hybrid":
        embedding = await get_embedding(query)
        bm25_task = loop.run_in_executor(
            _executor, bm25_index.get_top_n_ids, query, BM25_CANDIDATES
        )
        chroma_task = asyncio.to_thread(
            collection.query,
            query_embeddings=[embedding],
            n_results=VECTOR_CANDIDATES,
            include=["documents", "metadatas", "distances", "embeddings"],
        )
        bm25_results, chroma_response = await asyncio.gather(bm25_task, chroma_task)

        chroma_ids: list[str] = chroma_response["ids"][0]
        chroma_distances: list[float] = chroma_response["distances"][0]
        chroma_docs: list[str] = chroma_response["documents"][0]
        chroma_metas: list[dict] = chroma_response["metadatas"][0]
        chroma_embeddings: list[list[float]] = chroma_response["embeddings"][0]

        # Build chroma lookup
        chroma_lookup: dict[str, dict] = {
            cid: {
                "document": chroma_docs[i],
                "metadata": chroma_metas[i],
                "embedding": chroma_embeddings[i],
                "distance": chroma_distances[i],
            }
            for i, cid in enumerate(chroma_ids)
        }

        # ── Step 2: RRF fusion ────────────────────────────────────────────────
        fused = _rrf_fuse(bm25_results, chroma_ids, chroma_distances)
        top_ids = sorted(fused, key=lambda x: fused[x]["rrf_score"], reverse=True)[:RRF_CANDIDATES]

        # Build candidate list for reranker
        candidates: list[dict] = []
        for doc_id in top_ids:
            score_info = fused[doc_id]
            if doc_id in chroma_lookup:
                info = chroma_lookup[doc_id]
                candidates.append(
                    {
                        "id": doc_id,
                        "document": info["document"],
                        "metadata": info["metadata"],
                        "embedding": info["embedding"],
                        "bm25_score": score_info["bm25_score"],
                        "vector_score": score_info["vector_score"],
                        "rrf_score": score_info["rrf_score"],
                    }
                )
            # BM25-only hits (not in vector results) — fetch from ChromaDB
            # (skip embeddings for these to keep latency low)

        # ── Step 3: Cosine rerank ─────────────────────────────────────────────
        reranked = cosine_rerank(candidates, embedding, top_n=RERANK_TOP_N)

    elif mode == "bm25_only":
        bm25_results = await loop.run_in_executor(
            _executor, bm25_index.get_top_n_ids, query, BM25_CANDIDATES
        )
        if not bm25_results:
            return [], 0, SearchFacets()

        top_ids = [doc_id for doc_id, _ in bm25_results[:RERANK_TOP_N]]
        bm25_score_map = {doc_id: score for doc_id, score in bm25_results}

        # Fetch docs + metadata from ChromaDB
        chroma_response = await asyncio.to_thread(
            collection.get,
            ids=top_ids,
            include=["documents", "metadatas"],
        )
        id_to_doc = dict(zip(chroma_response["ids"], chroma_response["documents"] or []))
        id_to_meta = dict(zip(chroma_response["ids"], chroma_response["metadatas"] or []))

        reranked = [
            {
                "id": doc_id,
                "document": id_to_doc.get(doc_id, ""),
                "metadata": id_to_meta.get(doc_id, {}),
                "embedding": None,
                "bm25_score": bm25_score_map[doc_id],
                "vector_score": 0.0,
                "rrf_score": bm25_score_map[doc_id],
            }
            for doc_id in top_ids
            if doc_id in id_to_doc
        ]
        embedding = None  # not used below for bm25_only

    elif mode == "vector_only":
        embedding = await get_embedding(query)
        chroma_response = await asyncio.to_thread(
            collection.query,
            query_embeddings=[embedding],
            n_results=RERANK_TOP_N,
            include=["documents", "metadatas", "distances", "embeddings"],
        )
        chroma_ids = chroma_response["ids"][0]
        chroma_distances = chroma_response["distances"][0]
        chroma_docs = chroma_response["documents"][0]
        chroma_metas = chroma_response["metadatas"][0]
        chroma_embeddings = chroma_response["embeddings"][0]

        reranked = [
            {
                "id": chroma_ids[i],
                "document": chroma_docs[i],
                "metadata": chroma_metas[i],
                "embedding": chroma_embeddings[i],
                "bm25_score": 0.0,
                "vector_score": 1.0 - (chroma_distances[i] / 2.0),
                "rrf_score": 1.0 - (chroma_distances[i] / 2.0),
            }
            for i in range(len(chroma_ids))
        ]
        reranked = cosine_rerank(reranked, embedding, top_n=RERANK_TOP_N)
    else:
        return [], 0, SearchFacets()

    # ── Step 4: Apply metadata filters ───────────────────────────────────────
    filtered = [r for r in reranked if _apply_filters(r.get("metadata", {}), filters)]

    # Compute facets from full filtered set before pagination
    facets = _compute_facets(filtered)
    total = len(filtered)

    # ── Step 5: Paginate ─────────────────────────────────────────────────────
    start = (page - 1) * page_size
    end = start + page_size
    page_results_raw = filtered[start:end]

    # ── Step 6: Enrich with top_terms ────────────────────────────────────────
    page_results: list[SearchResult] = []
    for r in page_results_raw:
        meta = r.get("metadata", {})
        doc_id = r["id"]
        top_terms = bm25_index.get_top_terms(query, doc_id, n=5) if mode != "vector_only" else []
        page_results.append(
            SearchResult(
                id=doc_id,
                title=meta.get("title", doc_id),
                snippet=_make_snippet(r.get("document", "")),
                category=meta.get("category", "Unknown"),
                source=meta.get("source", ""),
                date=meta.get("date", ""),
                bm25_score=round(r.get("bm25_score", 0.0), 4),
                vector_score=round(r.get("vector_score", 0.0), 4),
                rrf_score=round(r.get("rrf_score", 0.0), 6),
                top_terms=top_terms,
            )
        )

    return page_results, total, facets
