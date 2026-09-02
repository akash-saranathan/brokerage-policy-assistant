"""Tests for local query transformation (decomposition + acronym expansion). Covers AC-07."""

from __future__ import annotations

from brokerage_assistant.retrieval.query_transform import decompose, expand_acronyms, transform_query


def test_single_part_query_is_not_split() -> None:
    query = "What is the margin requirement for index futures?"
    assert decompose(query) == [query]


def test_multi_part_query_is_decomposed() -> None:
    parts = decompose("What is the STT on equity delivery and what is the DP charge?")
    assert len(parts) == 2


def test_known_acronym_is_expanded() -> None:
    expanded = expand_acronyms("What is the margin for F&O positions?")
    assert "futures and options" in expanded.lower()


def test_unknown_terms_left_unchanged() -> None:
    query = "What is the settlement cycle for equity delivery?"
    assert expand_acronyms(query) == query


def test_transform_query_combines_decomposition_and_expansion() -> None:
    result = transform_query("What is the KYC requirement and what is the STT rate?")
    assert len(result) == 2
    assert any("know your customer" in r.lower() for r in result)
    assert any("securities transaction tax" in r.lower() for r in result)
