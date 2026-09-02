"""Cross-encoder reranking of fused candidates before generation (AC-04)."""

from __future__ import annotations

from functools import lru_cache

from sentence_transformers import CrossEncoder

from brokerage_assistant.ingestion.chunking import Chunk


@lru_cache(maxsize=None)
def _load_reranker(model_name: str) -> CrossEncoder:
    return CrossEncoder(model_name)


def rerank_with_scores(
    query: str, candidates: list[Chunk], model_name: str, top_k: int
) -> list[tuple[Chunk, float]]:
    """Rerank fused candidates with a cross-encoder, returning the final top_k with their scores.

    Scores are exposed (rather than just the chunks) so callers - generation's
    retrieval-confidence abstention gate, in Phase 3 - can act on how relevant
    the top result actually was, not just its rank.
    """
    if not candidates:
        return []
    model = _load_reranker(model_name)
    pairs = [(query, c.text) for c in candidates]
    scores = model.predict(pairs)
    ranked = sorted(zip(candidates, scores), key=lambda pair: pair[1], reverse=True)
    return [(chunk, float(score)) for chunk, score in ranked[:top_k]]


def rerank(query: str, candidates: list[Chunk], model_name: str, top_k: int) -> list[Chunk]:
    """Rerank fused candidates with a cross-encoder and return the final top_k (scores dropped)."""
    return [chunk for chunk, _ in rerank_with_scores(query, candidates, model_name, top_k)]
