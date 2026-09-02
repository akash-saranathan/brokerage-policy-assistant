"""Reciprocal Rank Fusion of multiple ranked result lists (AC-03: fusion stage).

RRF combines ranked lists from different retrieval methods (BM25, semantic)
using only rank position, not raw scores - which sidesteps the problem that
BM25 scores and vector-similarity scores are not on comparable scales.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FusedResult:
    chunk_id: str
    score: float


def reciprocal_rank_fusion(ranked_lists: list[list[str]], k: int = 60) -> list[FusedResult]:
    """Fuse ranked chunk-id lists: score(id) = sum over lists of 1 / (k + rank).

    ranked_lists: each inner list is chunk_ids in rank order, best first.
    Returns chunk ids sorted by fused score, descending.
    """
    scores: dict[str, float] = {}
    for ranked_ids in ranked_lists:
        for rank, chunk_id in enumerate(ranked_ids, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)

    fused = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [FusedResult(chunk_id=chunk_id, score=score) for chunk_id, score in fused]
