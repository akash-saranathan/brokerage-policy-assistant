"""Cross-encoder reranking of fused candidates before generation (AC-04)."""

from __future__ import annotations

from functools import lru_cache

from sentence_transformers import CrossEncoder

from brokerage_assistant.ingestion.chunking import Chunk


@lru_cache(maxsize=None)
def _load_reranker(model_name: str) -> CrossEncoder:
    return CrossEncoder(model_name)


def rerank(query: str, candidates: list[Chunk], model_name: str, top_k: int) -> list[Chunk]:
    """Rerank fused candidates with a cross-encoder and return the final top_k."""
    if not candidates:
        return []
    model = _load_reranker(model_name)
    pairs = [(query, c.text) for c in candidates]
    scores = model.predict(pairs)
    ranked = sorted(zip(candidates, scores), key=lambda pair: pair[1], reverse=True)
    return [chunk for chunk, _ in ranked[:top_k]]
