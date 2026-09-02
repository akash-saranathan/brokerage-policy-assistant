"""Tests for Reciprocal Rank Fusion. Covers AC-03 (fusing BM25 + semantic result lists)."""

from __future__ import annotations

from brokerage_assistant.retrieval.fusion import reciprocal_rank_fusion


def test_item_ranked_first_in_both_lists_wins() -> None:
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["a", "c", "b"]], k=60)
    assert fused[0].chunk_id == "a"


def test_item_present_in_only_one_list_is_still_scored() -> None:
    fused = reciprocal_rank_fusion([["a", "b"], ["c"]], k=60)
    assert {f.chunk_id for f in fused} == {"a", "b", "c"}


def test_appearing_in_both_lists_outranks_appearing_in_one() -> None:
    # "b" appears at rank 2 in both lists; "a" appears only once, at rank 1.
    fused = reciprocal_rank_fusion([["a", "b"], ["x", "b"]], k=60)
    scores = {f.chunk_id: f.score for f in fused}
    assert scores["b"] > scores["a"]


def test_empty_lists_produce_no_results() -> None:
    assert reciprocal_rank_fusion([[], []], k=60) == []
