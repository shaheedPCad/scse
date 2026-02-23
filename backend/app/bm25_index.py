"""BM25Okapi wrapper — builds an in-memory index from corpus documents."""

import re
import string
from typing import Optional

from rank_bm25 import BM25Okapi

_STOPWORDS = frozenset(
    "a an the and or but in on at to for of with is are was were be been being "
    "have has had do does did will would could should may might shall can".split()
)


def _tokenize(text: str) -> list[str]:
    text = text.lower()
    text = re.sub(r"[" + re.escape(string.punctuation) + r"]", " ", text)
    return [t for t in text.split() if t and t not in _STOPWORDS and len(t) > 1]


class BM25Index:
    def __init__(self) -> None:
        self._bm25: Optional[BM25Okapi] = None
        self._ids: list[str] = []
        self._tokenized_corpus: list[list[str]] = []

    def build(self, ids: list[str], documents: list[str]) -> None:
        """Build the BM25 index from a list of (id, document) pairs."""
        self._ids = ids
        self._tokenized_corpus = [_tokenize(doc) for doc in documents]
        self._bm25 = BM25Okapi(self._tokenized_corpus)

    @property
    def doc_count(self) -> int:
        return len(self._ids)

    def get_top_n_ids(self, query: str, n: int = 100) -> list[tuple[str, float]]:
        """Return top-n (id, score) pairs for the query."""
        if self._bm25 is None:
            return []
        tokens = _tokenize(query)
        if not tokens:
            return []
        scores = self._bm25.get_scores(tokens)
        # Get top-n indices sorted by score descending
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:n]
        return [(self._ids[i], float(scores[i])) for i in top_indices if scores[i] > 0]

    def get_top_terms(self, query: str, doc_id: str, n: int = 5) -> list[str]:
        """Return the top-n BM25 contributing terms from the query for this document."""
        if self._bm25 is None or doc_id not in self._ids:
            return []
        tokens = _tokenize(query)
        if not tokens:
            return []
        doc_idx = self._ids.index(doc_id)
        doc_tokens = set(self._tokenized_corpus[doc_idx])
        # Score each query token individually against the document
        term_scores: list[tuple[str, float]] = []
        for token in set(tokens):
            if token in doc_tokens:
                score = self._bm25.get_scores([token])[doc_idx]
                term_scores.append((token, score))
        term_scores.sort(key=lambda x: x[1], reverse=True)
        return [t for t, _ in term_scores[:n]]


# Module-level singleton
bm25_index = BM25Index()
