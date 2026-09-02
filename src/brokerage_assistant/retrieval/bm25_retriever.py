"""BM25 lexical retrieval over the corpus (AC-03: hybrid retrieval, lexical half)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from brokerage_assistant.ingestion.chunking import Chunk

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


@dataclass(frozen=True)
class RankedResult:
    chunk: Chunk
    score: float


class BM25Retriever:
    """In-memory BM25 index built once from all corpus chunks."""

    def __init__(self, chunks: list[Chunk]) -> None:
        self._chunks = chunks
        corpus_tokens = [_tokenize(c.text) for c in chunks]
        self._bm25 = BM25Okapi(corpus_tokens)

    def search(self, query: str, top_k: int) -> list[RankedResult]:
        """Return the top_k chunks ranked by BM25 score, best first."""
        if not self._chunks:
            return []
        scores = self._bm25.get_scores(_tokenize(query))
        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [RankedResult(chunk=self._chunks[i], score=float(scores[i])) for i in ranked_indices]
