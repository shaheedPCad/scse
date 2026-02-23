"""Pure numpy cosine reranker — no sklearn dependency."""

import numpy as np


def cosine_rerank(
    candidates: list[dict],
    query_embedding: list[float],
    top_n: int = 20,
) -> list[dict]:
    """
    Rerank candidates by cosine similarity between their stored embeddings
    and the query embedding. Returns top_n results.

    Each candidate dict must contain an "embedding" key.
    Candidates without embeddings are placed at the end.
    """
    if not candidates:
        return []

    with_emb = [c for c in candidates if c.get("embedding") is not None]
    without_emb = [c for c in candidates if c.get("embedding") is None]

    if not with_emb:
        return candidates[:top_n]

    q = np.array(query_embedding, dtype=np.float32)
    norm = np.linalg.norm(q)
    q = q / (norm + 1e-10)

    doc_embeddings = np.array([c["embedding"] for c in with_emb], dtype=np.float32)
    norms = np.linalg.norm(doc_embeddings, axis=1, keepdims=True)
    doc_embeddings = doc_embeddings / (norms + 1e-10)

    similarities = doc_embeddings @ q  # shape: (N,)

    sorted_indices = np.argsort(-similarities)

    reranked = []
    for i in sorted_indices:
        candidate = with_emb[i].copy()
        candidate["vector_score"] = float(similarities[i])
        reranked.append(candidate)

    reranked.extend(without_emb)
    return reranked[:top_n]
